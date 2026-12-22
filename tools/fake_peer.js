/* 테스트 전용: PeerJS API를 흉내 내는 가짜 Peer (BroadcastChannel 로 두 탭을 연결).
   샌드박스에서 UDP 반출이 막혀 실제 WebRTC ICE를 완성할 수 없을 때 앱 로직 검증용. */
(function(){
  var BC = new BroadcastChannel('fake-peerjs');
  function Ev(){ this._h = {}; }
  Ev.prototype.on = function(ev, fn){ (this._h[ev] = this._h[ev] || []).push(fn); return this; };
  Ev.prototype.off = function(ev, fn){ if(!this._h[ev]) return this; this._h[ev] = this._h[ev].filter(function(f){ return f !== fn; }); return this; };
  Ev.prototype._emit = function(ev){ var args = Array.prototype.slice.call(arguments, 1); (this._h[ev] || []).slice().forEach(function(fn){ try{ fn.apply(null, args); }catch(e){ console.error(e); } }); };

  function FakeConn(peer, remoteId, connId, initiator){ Ev.call(this); this.peer = peer; this.remoteId = remoteId; this.connId = connId; this.initiator = initiator; this.open = false; this._closed = false; }
  FakeConn.prototype = Object.create(Ev.prototype);
  FakeConn.prototype.send = function(data){ BC.postMessage({ t:'data', to:this.remoteId, from:this.peer.id, connId:this.connId, data: JSON.parse(JSON.stringify(data)) }); };
  FakeConn.prototype.close = function(){ if(this._closed) return; this._closed = true; this.open = false; BC.postMessage({ t:'connclose', to:this.remoteId, from:this.peer.id, connId:this.connId }); this._emit('close'); };
  FakeConn.prototype._recvClose = function(){ if(this._closed) return; this._closed = true; this.open = false; this._emit('close'); };

  function FakeCall(peer, remoteId){ Ev.call(this); this.peer = peer; this.remoteId = remoteId; this.closed = false; }
  FakeCall.prototype = Object.create(Ev.prototype);
  FakeCall.prototype.answer = function(){};
  FakeCall.prototype.close = function(){ if(this.closed) return; this.closed = true; BC.postMessage({ t:'callclose', to:this.remoteId, from:this.peer.id }); this._emit('close'); };

  function FakePeer(idOrOpts, opts){
    Ev.call(this);
    if(typeof idOrOpts === 'string'){ this.id = idOrOpts; this.explicit = true; }
    else { this.id = 'fake-' + Math.random().toString(36).slice(2, 10); this.explicit = false; }
    this._conns = {}; this._destroyed = false; this._dupCheck = false;
    var self = this;
    BC.addEventListener('message', function(e){ self._onMsg(e.data); });
    setTimeout(function(){
      if(self.explicit){
        self._dupCheck = true;
        BC.postMessage({ t:'ping', id: self.id, from: self.id });
        setTimeout(function(){ if(self._dupCheck){ self._dupCheck = false; self._emit('open', self.id); } }, 140);
      } else {
        self._emit('open', self.id);
      }
    }, 60);
  }
  FakePeer.prototype = Object.create(Ev.prototype);
  FakePeer.prototype._onMsg = function(m){
    if(this._destroyed || !m || !m.t) return;
    if(m.t === 'ping' && m.id === this.id && m.from !== this.id){ BC.postMessage({ t:'pong', id:this.id }); return; }
    if(m.t === 'pong' && m.id === this.id && this._dupCheck){ this._dupCheck = false; this._emit('error', { type:'unavailable-id' }); return; }
    if(m.to !== this.id) return;
    if(m.t === 'connect'){
      var conn = new FakeConn(this, m.from, m.connId, false);
      this._conns[m.connId] = conn; conn.open = true;
      this._emit('connection', conn);
      BC.postMessage({ t:'connected', to:m.from, from:this.id, connId:m.connId });
      conn._emit('open');
    } else if(m.t === 'connected'){
      var c = this._conns[m.connId]; if(c){ c.open = true; c._emit('open'); }
    } else if(m.t === 'data'){
      var c2 = this._conns[m.connId]; if(c2) c2._emit('data', m.data);
    } else if(m.t === 'connclose'){
      var c3 = this._conns[m.connId]; if(c3) c3._recvClose();
    } else if(m.t === 'call'){
      var call = new FakeCall(this, m.from);
      this._conns['call-' + m.from] = call;
      this._emit('call', call);
      // 가짜 상대 화면: 테스트용 가상 카메라 스트림을 상대 스트림처럼 전달
      setTimeout(function(){ if(navigator.mediaDevices && navigator.mediaDevices.getUserMedia){ navigator.mediaDevices.getUserMedia({ video:true }).then(function(s){ call._emit('stream', s); }).catch(function(){}); } }, 300);
    } else if(m.t === 'callclose'){
      var c4 = this._conns['call-' + m.from]; if(c4) c4._emit('close');
    }
  };
  FakePeer.prototype.connect = function(targetId, opts){
    var connId = 'c-' + Math.random().toString(36).slice(2, 10);
    var conn = new FakeConn(this, targetId, connId, true);
    this._conns[connId] = conn;
    var self = this;
    setTimeout(function(){ BC.postMessage({ t:'connect', to: targetId, from: self.id, connId: connId }); }, 30);
    setTimeout(function(){
      if(!conn.open && !conn._closed && !self._destroyed){ self._emit('error', { type:'peer-unavailable', message: 'Could not connect to peer ' + targetId }); }
    }, 650);
    return conn;
  };
  FakePeer.prototype.call = function(targetId, stream){
    var call = new FakeCall(this, targetId);
    var self = this;
    setTimeout(function(){ BC.postMessage({ t:'call', to: targetId, from: self.id }); }, 30);
    setTimeout(function(){ if(navigator.mediaDevices && navigator.mediaDevices.getUserMedia){ navigator.mediaDevices.getUserMedia({ video:true }).then(function(s){ call._emit('stream', s); }).catch(function(){}); } }, 300);
    return call;
  };
  FakePeer.prototype.destroy = function(){
    this._destroyed = true;
    var self = this;
    Object.keys(this._conns).forEach(function(k){ var c = self._conns[k]; try{ c.open = false; c._emit('close'); }catch(e){} });
    BC.postMessage({ t:'bye', from: this.id });
  };

  Object.defineProperty(window, 'Peer', { get: function(){ return FakePeer; }, set: function(){}, configurable: true });
})();
