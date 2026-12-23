/* 테스트용 가짜 Gemini Live WebSocket (브라우저 테스트에서만 주입)
   - 실제 서버 대신 setup/setupComplete, 24kHz PCM 오디오 청크, 전사, interrupted, turnComplete 등을 흉내 낸다.
   - window.__gemini 로 주고받은 내용을 검사할 수 있다.
   - window.__geminiMode = 'fail' 이면 setup 직후 비정상 종료(1007)로 연결 실패를 흉내 낸다. */
(function () {
  if (window.__fakeGeminiInstalled) return;
  window.__fakeGeminiInstalled = true;

  const G = window.__gemini = {
    connections: [],
    setups: [],
    clientTexts: [],
    toolResponses: [],
    toolCalls: [],
    audioChunks: 0,
    lastSetup: null,
    ws: null,
    failCount: 0
  };

  function toB64(i16) {
    const bytes = new Uint8Array(i16.buffer, i16.byteOffset, i16.byteLength);
    let s = '';
    for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
    return btoa(s);
  }
  function makeTonePcm(rate, seconds, freq) {
    const n = Math.floor(rate * seconds);
    const out = new Int16Array(n);
    for (let i = 0; i < n; i++) {
      out[i] = Math.round(Math.sin((2 * Math.PI * (freq || 440) * i) / rate) * 9000 * Math.sin((Math.PI * i) / n));
    }
    return out;
  }
  const TONE_B64 = toB64(makeTonePcm(24000, 0.32, 520));

  class FakeWS {
    constructor(url) {
      this.url = url;
      this.readyState = 0;
      this.binaryType = 'blob';
      this.onopen = null; this.onmessage = null; this.onerror = null; this.onclose = null;
      this._sent = [];
      this._gen = 0;
      G.connections.push(this);
      G.ws = this;
      setTimeout(() => {
        if (this.readyState !== 0) return;
        this.readyState = 1;
        if (this.onopen) this.onopen({});
      }, 30);
    }
    send(data) {
      if (this.readyState !== 1) throw new Error('FakeWS not open');
      this._sent.push(String(data));
      let msg; try { msg = JSON.parse(String(data)); } catch (e) { return; }
      this._handle(msg);
    }
    close(code) {
      if (this.readyState === 3) return;
      this.readyState = 3;
      setTimeout(() => { if (this.onclose) this.onclose({ code: code || 1000 }); }, 5);
    }
    _emit(obj, asBlob) {
      if (this.readyState !== 1) return;
      const raw = JSON.stringify(obj);
      if (this.onmessage) this.onmessage({ data: asBlob ? new Blob([raw]) : raw });
    }
    _handle(msg) {
      const mode = window.__geminiMode || 'ok';
      if (msg.setup) {
        G.lastSetup = msg.setup;
        G.setups.push(msg.setup);
        if (mode === 'fail') {
          G.failCount++;
          setTimeout(() => {
            this.readyState = 3;
            if (this.onclose) this.onclose({ code: 1007, reason: 'API key not valid' });
          }, 40);
          return;
        }
        setTimeout(() => this._emit({ setupComplete: {} }, true), 45);
        return;
      }
      if (msg.clientContent) {
        const parts = (msg.clientContent.turns || []).map(t => (t.parts || []).map(p => p.text || '').join(' '));
        const text = parts.join(' ');
        G.clientTexts.push(text);
        if (text.indexOf('[통화 시작]') >= 0) this._replyText('안녕! 나는 요정이야. 너는 이름이 뭐야?');
        else if (text.indexOf('[버튼: 하트]') >= 0) this._replyText('하트 받았어요! 와, 고마워!');
        else if (text.indexOf('[버튼: 딸기]') >= 0) this._replyText('와! 딸기 고마워~ 냠냠!');
        else if (text.indexOf('[버튼: 춤]') >= 0) this._replyText('좋아요! 같이 춤춰 볼까요?');
        else if (text.indexOf('[버튼: 왕관]') >= 0) this._replyText('반짝반짝 왕관이 나타났어요!');
        else if (text.indexOf('[버튼: 고양이 귀]') >= 0) this._replyText('야옹! 고양이 귀가 생겼어요!');
        else if (text.indexOf('[버튼: 응]') >= 0) this._replyText('응! 네 마음이 참 좋아요!');
        else if (text.indexOf('[버튼: 아니]') >= 0) this._replyText('괜찮아요! 다른 놀이를 해 볼까요?');
        else if (text.indexOf('[터치: 머리]') >= 0) this._replyText('머리 쓰다듬어 줬네! 기분 좋아~');
        else if (text.indexOf('[터치: 코]') >= 0) this._replyText('에취! 코가 간질간질해!');
        else if (text.indexOf('[터치: 볼]') >= 0) this._replyText('꺄아! 볼이 간질간질해!');
        else if (text.indexOf('[터치: 배]') >= 0) this._replyText('까르르! 배가 통통 튀어!');
        else this._replyText('그렇구나!');
        return;
      }
      if (msg.toolResponse) {
        const rs = msg.toolResponse.functionResponses || [];
        G.toolResponses.push(rs);
        const nameResp = rs.find(r => r.name === 'set_caller_name');
        if (nameResp && nameResp.response && nameResp.response.ok) {
          this._replyText('좋아, ' + nameResp.response.callAs + '! 만나서 반가워.');
        }
        return;
      }
      if (msg.realtimeInput && msg.realtimeInput.audio) {
        G.audioChunks++;
        return;
      }
    }
    _replyText(text) {
      const g = ++this._gen;
      const later = (ms, obj) => setTimeout(() => { if (this._gen === g && this.readyState === 1) this._emit(obj); }, ms);
      this._emit({ serverContent: { outputTranscription: { text } } });
      const audio = { serverContent: { modelTurn: { parts: [{ inlineData: { mimeType: 'audio/pcm;rate=24000', data: TONE_B64 } }] } } };
      later(420, audio);
      later(480, audio);
      later(540, { serverContent: { generationComplete: true } });
      later(570, { serverContent: { turnComplete: true, interactionStatus: 'IDLE' } });
    }
  }
  FakeWS.CONNECTING = 0; FakeWS.OPEN = 1; FakeWS.CLOSING = 2; FakeWS.CLOSED = 3;

  window.WebSocket = FakeWS;

  /* 테스트에서 서버 이벤트를 흉내 낼 때 쓰는 도우미 */
  window.__geminiServerSay = function (text) {
    const ws = G.ws; if (!ws) return;
    ws._replyText(text);
  };
  window.__geminiUserSays = function (text) {
    const ws = G.ws; if (!ws) return;
    ws._emit({ serverContent: { inputTranscription: { text: text }, turnComplete: true, interactionStatus: 'IDLE' } });
  };
  window.__geminiInterrupt = function () {
    const ws = G.ws; if (!ws) return;
    ws._gen++;
    ws._emit({ serverContent: { interrupted: true, turnComplete: true } });
  };
  window.__geminiResumeHandle = function (h) {
    const ws = G.ws; if (!ws) return;
    ws._emit({ sessionResumptionUpdate: { resumable: true, newHandle: h } });
  };
  window.__geminiDrop = function (code) {
    const ws = G.ws; if (!ws) return;
    ws.readyState = 3;
    if (ws.onclose) ws.onclose({ code: code || 1006 });
  };
  window.__geminiGoAway = function () {
    const ws = G.ws; if (!ws) return;
    ws._emit({ goAway: { timeLeft: '30s' } });
  };
  /* 도구 호출 흉내: functionCalls 배열을 그대로 서버 toolCall로 보낸다 */
  window.__geminiToolCall = function (calls) {
    const ws = G.ws; if (!ws) return;
    G.toolCalls.push(calls);
    ws._emit({ toolCall: { functionCalls: calls } });
  };
  window.__geminiExpr = function (expr) {
    window.__geminiToolCall([{ id: 'fc-expr-' + Date.now(), name: 'set_expression', args: { expression: expr } }]);
  };
  window.__geminiSetName = function (name) {
    window.__geminiToolCall([{ id: 'fc-name-' + Date.now(), name: 'set_caller_name', args: { name: name } }]);
  };
})();
