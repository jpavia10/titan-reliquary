/* chronos native intro (Titan Reliquary World #chronos) */
(function () {
  "use strict";
  var I = window.TitanIntro; if (!I) return;
  var FRAG = [
    "void main(){",
    "  vec2 p = (gl_FragCoord.xy - 0.5*R)/R.y; float t = T; float r = length(p); float a = atan(p.y, p.x);",
    "  vec3 base = vec3(0.035, 0.051, 0.094);",
    "  vec3 glow = vec3(.88,.68,.30)*(exp(-abs(r-.20)*90.) + exp(-abs(r-.14)*95.) + exp(-abs(sin(a*12.+t*.9))*r*65.)*step(r,.20));",
    "  vec3 col = base + glow * smoothstep(0.0, 1.1, t);",
    "  vec2 cuv = (p / 0.34) + 0.5;",
    "  if (cuv.x > 0.0 && cuv.x < 1.0 && cuv.y > 0.0 && cuv.y < 1.0) {",
    "    vec4 tx = texture2D(TX, cuv);",
    "    col = mix(col, tx.rgb, tx.a * smoothstep(1.1, 2.2, t));",
    "  }",
    "  gl_FragColor = vec4(col, 1.0);",
    "}"
  ].join("\n");
  function cardTex() {
    var c = document.createElement("canvas"); c.width = 512; c.height = 512;
    var g = c.getContext("2d");
    g.fillStyle = "#f5f1e6"; g.textAlign = "center"; g.textBaseline = "middle";
    g.font = "italic 500 22px Georgia, serif"; g.fillText("planetary brass & starlight", 256, 178);
    g.font = "600 54px Georgia, serif"; g.fillText("TITAN", 256, 242);
    g.font = "600 34px Georgia, serif"; g.fillText("RELIQUARY", 256, 296);
    g.font = "italic 20px Georgia, serif"; g.fillText("in the chronos astrolabe", 256, 350);
    return c;
  }
  I.reg("chronos", {
    dur: 4.2, still: 4.0,
    init: function (C) { C.L = I.gl(C, FRAG, { scale: 1 }); if (C.L) C.L.tex(cardTex()); },
    draw: function (C, t) {
      var g = C.g, W = C.W, H = C.H;
      g.clearRect(0, 0, W, H);
      if (C.L && C.L.draw(t, [0, 0.22, 0, 0], [0, 0, 0, 0])) return;
      g.fillStyle = "#090d18"; g.fillRect(0, 0, W, H);
      var r = Math.min(W, H) * 0.22, cx = W / 2, cy = H / 2;
      g.strokeStyle = "#e8bf6a"; g.lineWidth = 2; g.beginPath(); g.arc(cx, cy, r, 0, 6.283); g.stroke();
      if (t > 1.2) {
        g.save(); g.globalAlpha = Math.min(1, (t - 1.2) / 0.8);
        g.fillStyle = "#f5f1e6"; g.textAlign = "center"; g.textBaseline = "middle";
        var fs = Math.min(r * 0.36, 48);
        g.font = "600 " + fs + "px Georgia, serif"; g.fillText("TITAN", cx, cy - fs * 0.35);
        g.font = "600 " + (fs * 0.65) + "px Georgia, serif"; g.fillText("RELIQUARY", cx, cy + fs * 0.45);
        g.restore();
      }
    },
    sound: function (C) {
      var A = I.audio(C); if (!A) return;
      A.noise(0.0, 3.8, { type: "bandpass", f: 520, q: 1.2, v: 0.025, shape: [[0.3, 0.025], [2.0, 0.03], [3.8, 0.0001]] });
    }
  });
})();
