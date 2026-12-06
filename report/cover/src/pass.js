(() => {
  // mark.ts
  var MARK = [
    { amber: true, d: "M49.45 -126.80Q36.80 -126.80 30.00 -133.59Q23.20 -140.39 23.20 -153.28V-154.22Q23.20 -166.88 30.00 -173.67Q36.80 -180.47 49.45 -180.47H56.48Q65.86 -180.47 72.42 -187.03Q78.98 -193.59 78.98 -202.97V-296.02Q78.98 -312.42 85.55 -326.84Q92.11 -341.25 103.48 -351.80Q114.84 -362.34 129.38 -367.73Q140.86 -371.95 148.01 -365.04Q155.16 -358.12 155.16 -345.94V-345.00Q155.16 -336.33 151.41 -330.23Q147.66 -324.14 142.85 -318.40Q138.05 -312.66 134.77 -304.69Q133.83 -302.81 133.24 -300.59Q132.66 -298.36 132.66 -296.02V-202.97Q132.66 -189.38 127.97 -176.60Q123.28 -163.83 114.38 -153.75Q123.28 -143.44 127.97 -130.66Q132.66 -117.89 132.66 -104.30V-11.25Q132.66 -8.91 133.24 -6.80Q133.83 -4.69 134.77 -2.58Q138.05 5.16 142.85 11.02Q147.66 16.88 151.41 22.85Q155.16 28.83 155.16 37.50V38.44Q155.16 50.62 148.01 57.66Q140.86 64.69 129.38 60.47Q114.61 55.08 103.36 44.41Q92.11 33.75 85.55 19.45Q78.98 5.16 78.98 -11.25V-104.30Q78.98 -113.67 72.42 -120.23Q65.86 -126.80 56.48 -126.80Z" },
    { amber: false, d: "M217.50 91.41Q201.80 91.41 193.12 82.73Q184.45 74.06 184.45 58.36V-229.45Q184.45 -244.92 193.01 -253.48Q201.56 -262.03 217.03 -262.03H227.11Q242.58 -262.03 251.13 -253.48Q259.69 -244.92 259.69 -229.45V-216.33Q265.31 -228.52 276.80 -239.77Q288.28 -251.02 304.57 -258.16Q320.86 -265.31 340.08 -265.31Q369.61 -265.31 393.40 -247.97Q417.19 -230.62 431.25 -200.16Q445.31 -169.69 445.31 -130.55Q445.31 -91.88 431.25 -61.41Q417.19 -30.94 393.16 -13.48Q369.14 3.98 339.38 3.98Q320.62 3.98 304.92 -2.58Q289.22 -9.14 277.85 -19.80Q266.48 -30.47 260.86 -42.19V58.36Q260.86 74.06 252.19 82.73Q243.52 91.41 227.81 91.41ZM259.22 -130.78Q259.22 -110.39 266.13 -94.10Q273.05 -77.81 285.23 -68.32Q297.42 -58.83 313.12 -58.83Q329.30 -58.83 341.84 -68.32Q354.38 -77.81 361.52 -94.22Q368.67 -110.62 368.67 -130.78Q368.67 -150.94 361.52 -167.23Q354.38 -183.52 341.95 -193.01Q329.53 -202.50 313.12 -202.50Q297.42 -202.50 285.23 -193.12Q273.05 -183.75 266.13 -167.58Q259.22 -151.41 259.22 -130.78Z" },
    { amber: false, d: "M517.97 -360.94Q533.67 -360.94 542.34 -352.27Q551.02 -343.59 551.02 -327.89V-33.05Q551.02 -17.34 542.34 -8.67Q533.67 0.00 517.97 0.00H507.66Q491.95 0.00 483.28 -8.67Q474.61 -17.34 474.61 -33.05V-327.89Q474.61 -343.59 483.28 -352.27Q491.95 -360.94 507.66 -360.94Z" },
    { amber: false, d: "M763.12 -52.73Q752.34 -26.95 730.78 -11.84Q709.22 3.28 680.62 3.28Q654.61 3.28 634.22 -9.26Q613.83 -21.80 602.34 -44.06Q590.86 -66.33 590.86 -95.39V-228.98Q590.86 -244.69 599.53 -253.36Q608.20 -262.03 623.91 -262.03H634.22Q649.92 -262.03 658.59 -253.36Q667.27 -244.69 667.27 -228.98V-109.69Q667.27 -95.16 673.01 -84.02Q678.75 -72.89 688.83 -66.68Q698.91 -60.47 712.03 -60.47Q725.86 -60.47 736.52 -67.15Q747.19 -73.83 753.40 -85.78Q759.61 -97.73 759.61 -113.20V-228.98Q759.61 -244.69 768.28 -253.36Q776.95 -262.03 792.66 -262.03H802.97Q818.67 -262.03 827.34 -253.36Q836.02 -244.69 836.02 -228.98V-32.11Q836.02 -16.88 827.58 -8.44Q819.14 0.00 803.91 0.00H795.47Q780.47 0.00 772.15 -8.20Q763.83 -16.41 763.59 -31.41Z" },
    { amber: false, d: "M895.31 0.00Q881.25 0.00 873.16 -7.27Q865.08 -14.53 864.61 -25.43Q864.14 -36.33 873.05 -47.11L943.83 -133.59L877.97 -214.69Q869.06 -225.70 869.41 -236.60Q869.77 -247.50 877.97 -254.77Q886.17 -262.03 900.23 -262.03H902.11Q909.14 -262.03 914.18 -260.74Q919.22 -259.45 923.44 -256.41Q927.66 -253.36 931.88 -247.97L985.08 -183.05L1038.28 -247.97Q1042.50 -253.36 1046.72 -256.41Q1050.94 -259.45 1055.98 -260.74Q1061.02 -262.03 1068.05 -262.03H1069.92Q1083.98 -262.03 1092.07 -254.77Q1100.16 -247.50 1100.62 -236.60Q1101.09 -225.70 1092.19 -214.92L1025.62 -133.59L1095.94 -47.34Q1104.84 -36.33 1104.38 -25.43Q1103.91 -14.53 1095.82 -7.27Q1087.73 0.00 1073.67 0.00H1071.56Q1064.77 0.00 1059.73 -1.29Q1054.69 -2.58 1050.47 -5.62Q1046.25 -8.67 1041.80 -14.06L984.61 -84.14L926.95 -14.06Q922.73 -8.67 918.52 -5.62Q914.30 -2.58 909.26 -1.29Q904.22 0.00 897.19 0.00Z" },
    { amber: true, d: "M1147.73 60.47Q1136.25 64.69 1129.10 57.66Q1121.95 50.62 1121.95 38.44V37.50Q1121.95 28.83 1125.70 22.85Q1129.45 16.88 1134.26 11.02Q1139.06 5.16 1142.11 -2.58Q1143.28 -4.69 1143.87 -6.91Q1144.45 -9.14 1144.45 -11.25V-104.30Q1144.45 -117.89 1149.14 -130.66Q1153.83 -143.44 1162.50 -153.75Q1153.83 -163.83 1149.14 -176.60Q1144.45 -189.38 1144.45 -202.97V-296.02Q1144.45 -298.36 1143.87 -300.59Q1143.28 -302.81 1142.11 -304.69Q1139.06 -312.66 1134.26 -318.40Q1129.45 -324.14 1125.70 -330.23Q1121.95 -336.33 1121.95 -345.00V-345.94Q1121.95 -358.12 1129.10 -365.04Q1136.25 -371.95 1147.73 -367.73Q1162.27 -362.34 1173.63 -351.80Q1185.00 -341.25 1191.56 -326.84Q1198.12 -312.42 1198.12 -296.02V-202.97Q1198.12 -193.59 1204.69 -187.03Q1211.25 -180.47 1220.39 -180.47H1227.42Q1240.08 -180.47 1246.99 -173.67Q1253.91 -166.88 1253.91 -154.22V-153.28Q1253.91 -140.39 1246.99 -133.59Q1240.08 -126.80 1227.42 -126.80H1220.39Q1211.25 -126.80 1204.69 -120.23Q1198.12 -113.67 1198.12 -104.30V-11.25Q1198.12 5.16 1191.56 19.45Q1185.00 33.75 1173.63 44.41Q1162.27 55.08 1147.73 60.47Z" }
  ];

  // badge.ts
  var ARTS = /* @__PURE__ */ new Map();
  var W = 640;
  var H = 900;
  var PAPER = "#f4f1ec";
  var GROUND = "#1e1e1e";
  var MUTE = "rgba(244,241,236,0.56)";
  var GHOST = "rgba(244,241,236,0.07)";
  var AMBER = "#d8a25e";
  var F = {
    /* The brand face (base.css): Allo for every printed word. No hand-lettering on the pass (lead, 5 Dec). */
    head: "Allo, system-ui, sans-serif",
    ui: "Allo, system-ui, sans-serif"
  };
  async function fontsReady() {
    if (typeof document === "undefined" || !document.fonts) return;
    await Promise.all([
      document.fonts.load(`700 64px ${F.head}`),
      document.fonts.load(`600 24px ${F.ui}`),
      document.fonts.load(`800 40px ${F.head}`)
    ]).catch(() => void 0);
  }
  function canvas(w, h) {
    const c = document.createElement("canvas");
    c.width = w;
    c.height = h;
    return [c, c.getContext("2d")];
  }
  function rounded(x, l, t, w, h, r) {
    x.beginPath();
    x.roundRect(l, t, w, h, r);
  }
  function wrap(x, text, max, lines) {
    const words = text.split(/\s+/);
    const out = [];
    let cur = "";
    for (const w of words) {
      const next = cur ? `${cur} ${w}` : w;
      if (x.measureText(next).width <= max) cur = next;
      else {
        out.push(cur);
        cur = w;
        if (out.length === lines) break;
      }
    }
    if (out.length < lines && cur) out.push(cur);
    if (out.length === lines && words.join(" ") !== out.join(" ")) {
      let last = out[lines - 1];
      while (last && x.measureText(`${last}\u2026`).width > max) last = last.slice(0, -1);
      out[lines - 1] = `${last.trimEnd()}\u2026`;
    }
    return out;
  }
  var bar = (x, l, t, w, h) => {
    x.fillStyle = GHOST;
    rounded(x, l, t, w, h, h / 2);
    x.fill();
  };
  function grain(x, w, h, alpha) {
    let s = 7;
    const r = () => (s = s * 16807 % 2147483647) / 2147483647;
    for (let i = 0; i < w * h / 90; i++) {
      x.fillStyle = `rgba(244,241,236,${alpha * r()})`;
      x.fillRect(r() * w, r() * h, 1.4, 1.4);
    }
  }
  var glow = (x, strength) => {
    const g = x.createRadialGradient(W / 2, H * 1.08, 20, W / 2, H * 1.08, H * 0.8);
    g.addColorStop(0, `rgba(216,162,94,${strength})`);
    g.addColorStop(0.5, `rgba(216,162,94,${strength * 0.25})`);
    g.addColorStop(1, "rgba(216,162,94,0)");
    x.fillStyle = g;
    x.fillRect(0, 0, W, H);
  };
  function mark(x, l, t, h, ink = PAPER) {
    const k = h / 464;
    x.save();
    x.translate(l - 23 * k, t + 372 * k);
    x.scale(k, k);
    for (const p of MARK) {
      x.fillStyle = p.amber ? AMBER : ink;
      x.fill(new Path2D(p.d));
    }
    x.restore();
    return 1231 * k;
  }
  var slot = (x) => {
    x.fillStyle = "rgba(0,0,0,0.55)";
    rounded(x, W / 2 - 54, 26, 108, 18, 9);
    x.fill();
  };
  var initialsOf = (name) => name.trim().split(/\s+/).slice(0, 2).map((w) => w[0].toUpperCase()).join("");
  function chip(x, l, mid, text, filled) {
    x.font = `600 22px ${F.ui}`;
    const w = x.measureText(text).width + 34;
    rounded(x, l, mid - 22, w, 44, 22);
    if (filled) {
      x.fillStyle = "rgba(244,241,236,0.09)";
      x.fill();
    } else {
      x.strokeStyle = "rgba(244,241,236,0.16)";
      x.lineWidth = 1.5;
      x.stroke();
    }
    x.fillStyle = filled ? "rgba(244,241,236,0.9)" : MUTE;
    x.textBaseline = "middle";
    x.fillText(text, l + 17, mid + 1);
    x.textBaseline = "alphabetic";
    return w;
  }
  function chips(x, l, mid, words, filled, ghost) {
    if (!words?.length) {
      for (const w of ghost) {
        x.fillStyle = GHOST;
        rounded(x, l, mid - 22, w, 44, 22);
        x.fill();
        l += w + 10;
      }
      return;
    }
    for (const t of words) {
      x.font = `600 22px ${F.ui}`;
      if (l + x.measureText(t).width + 34 > W - 44) break;
      l += chip(x, l, mid, t, filled) + 10;
    }
  }
  function seal(x, cx, cy, r, state) {
    if (state === "none") {
      x.beginPath();
      x.arc(cx, cy, r, 0, Math.PI * 2);
      x.fillStyle = GHOST;
      x.fill();
      return;
    }
    x.strokeStyle = AMBER;
    x.lineCap = "round";
    x.lineWidth = 3;
    for (let i = 0; i < 24; i++) {
      const a = i / 24 * Math.PI * 2;
      x.beginPath();
      x.moveTo(cx + Math.cos(a) * (r - 4), cy + Math.sin(a) * (r - 4));
      x.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r);
      x.stroke();
    }
    x.beginPath();
    x.arc(cx, cy, r - 10, 0, Math.PI * 2);
    if (state === "proven") {
      x.fillStyle = AMBER;
      x.fill();
      x.strokeStyle = GROUND;
      x.lineWidth = 4.5;
      x.lineJoin = "round";
      x.beginPath();
      x.moveTo(cx - 10, cy + 1);
      x.lineTo(cx - 3, cy + 8);
      x.lineTo(cx + 11, cy - 8);
      x.stroke();
    } else {
      x.strokeStyle = AMBER;
      x.lineWidth = 2.5;
      x.stroke();
      x.beginPath();
      x.arc(cx, cy, 5, 0, Math.PI * 2);
      x.fillStyle = AMBER;
      x.fill();
    }
    x.lineCap = "butt";
  }
  function flag(x, l, base) {
    x.strokeStyle = AMBER;
    x.lineWidth = 2.5;
    x.lineCap = "round";
    x.beginPath();
    x.moveTo(l, base);
    x.lineTo(l, base - 18);
    x.stroke();
    x.fillStyle = AMBER;
    x.beginPath();
    x.moveTo(l + 1, base - 18);
    x.lineTo(l + 13, base - 14);
    x.lineTo(l + 1, base - 10);
    x.closePath();
    x.fill();
    x.lineCap = "butt";
  }
  function front(f, chalk = PAPER) {
    const [c, x] = canvas(W, H);
    x.fillStyle = GROUND;
    x.fillRect(0, 0, W, H);
    glow(x, 0.3);
    slot(x);
    mark(x, 44, 78, 40);
    x.textBaseline = "alphabetic";
    if (f.term) {
      x.font = `600 17px ${F.ui}`;
      const tw = x.measureText(f.term).width + 28;
      rounded(x, W - 44 - tw, 80, tw, 34, 17);
      x.strokeStyle = "rgba(244,241,236,0.14)";
      x.lineWidth = 1.5;
      x.stroke();
      x.fillStyle = MUTE;
      x.textBaseline = "middle";
      x.fillText(f.term, W - 44 - tw + 14, 98);
      x.textBaseline = "alphabetic";
    }
    const mx = 44 + 50;
    const my = 288;
    x.beginPath();
    x.arc(mx, my, 50, 0, Math.PI * 2);
    if (f.name) {
      const g = x.createLinearGradient(mx, my - 50, mx, my + 50);
      g.addColorStop(0, chalk);
      g.addColorStop(1, shade(chalk, 0.72));
      x.fillStyle = g;
      x.fill();
      x.fillStyle = GROUND;
      x.font = `800 40px ${F.head}`;
      x.textAlign = "center";
      x.textBaseline = "middle";
      x.fillText(initialsOf(f.name), mx, my + 2);
      x.textAlign = "left";
      x.textBaseline = "alphabetic";
    } else {
      x.fillStyle = GHOST;
      x.fill();
    }
    let y = 498;
    const nx = mx + 50 + 28;
    if (f.name) {
      x.fillStyle = PAPER;
      let size = 76;
      x.font = `800 ${size}px ${F.head}`;
      while (x.measureText(f.name).width > W - 44 - nx && size > 36) x.font = `800 ${size -= 4}px ${F.head}`;
      x.textBaseline = "middle";
      x.fillText(f.name, nx, my + 4);
      x.textBaseline = "alphabetic";
    } else bar(x, nx, my - 27, 300, 54);
    chips(x, 44, 418, f.line?.split(/\s*·\s*/).filter(Boolean), false, [130, 110]);
    y = 498;
    x.fillStyle = AMBER;
    x.font = `800 72px ${F.head}`;
    x.fillText("\u201C", 40, y + 34);
    if (f.intro) {
      x.fillStyle = "rgba(244,241,236,0.92)";
      x.font = `600 27px ${F.ui}`;
      let ly = y + 22;
      for (const l of wrap(x, f.intro, W - 88 - 44, 2)) {
        x.fillText(l, 88, ly);
        ly += 37;
      }
    } else {
      bar(x, 88, y + 2, W - 176, 22);
      bar(x, 88, y + 38, W - 260, 22);
    }
    chips(x, 44, 618, f.tags, true, [112, 96, 84]);
    const sy = 712;
    const art = f.teach?.art ? ARTS.get(f.teach.art) : void 0;
    if (art?.complete && art.naturalWidth) {
      x.save();
      x.beginPath();
      x.arc(44 + 36, sy, 30, 0, Math.PI * 2);
      x.clip();
      const k = Math.max(60 / art.naturalWidth, 60 / art.naturalHeight);
      x.drawImage(art, 44 + 36 - art.naturalWidth * k / 2, sy - art.naturalHeight * k / 2, art.naturalWidth * k, art.naturalHeight * k);
      x.restore();
      x.strokeStyle = AMBER;
      x.lineWidth = 2.5;
      x.beginPath();
      x.arc(44 + 36, sy, 33, 0, Math.PI * 2);
      x.stroke();
    } else seal(x, 44 + 36, sy, 36, f.teach ? f.teach.proven ? "proven" : "claimed" : "none");
    if (f.teach) {
      x.fillStyle = MUTE;
      x.font = `600 17px ${F.ui}`;
      x.fillText(f.teach.label ?? (f.teach.proven ? "Proven \xB7 can teach" : "Can teach"), 134, sy - 8);
      x.fillStyle = PAPER;
      let size = 30;
      x.font = `700 ${size}px ${F.head}`;
      while (x.measureText(f.teach.topic).width > W - 178 && size > 18) x.font = `700 ${size -= 2}px ${F.head}`;
      x.fillText(f.teach.topic, 134, sy + 26);
    } else {
      bar(x, 134, sy - 24, 110, 16);
      bar(x, 134, sy + 2, 200, 24);
    }
    x.strokeStyle = "rgba(244,241,236,0.1)";
    x.lineWidth = 2;
    x.beginPath();
    x.moveTo(44, 786);
    x.lineTo(W - 44, 786);
    x.stroke();
    flag(x, 46, 826);
    x.fillStyle = MUTE;
    x.font = `600 16px ${F.ui}`;
    x.fillText("Heading for", 66, 824);
    if (f.heading) {
      x.fillStyle = PAPER;
      x.font = `700 26px ${F.head}`;
      x.fillText(wrap(x, f.heading, 300, 1)[0], 44, 860);
    } else bar(x, 44, 838, 220, 24);
    const target = f.days?.target ?? 5;
    const kept = f.days?.kept ?? 0;
    const seg = 22;
    const gap = 6;
    const right = W - 44;
    const left = right - 7 * seg - 6 * gap;
    x.textAlign = "right";
    x.fillStyle = PAPER;
    x.font = `700 20px ${F.ui}`;
    const count = `${kept}/${target}`;
    x.fillText(count, right, 825);
    const cw = x.measureText(count).width;
    x.fillStyle = MUTE;
    x.font = `600 16px ${F.ui}`;
    x.fillText("Proof-days", right - cw - 10, 824);
    x.textAlign = "left";
    for (let i = 0; i < 7; i++) {
      const l = left + i * (seg + gap);
      rounded(x, l, 842, seg, 14, 4);
      if (i < kept) {
        x.fillStyle = "#8fd3a6";
        x.fill();
      } else if (i < target) {
        x.strokeStyle = "rgba(216,162,94,0.8)";
        x.lineWidth = 2;
        x.stroke();
      } else {
        x.fillStyle = "rgba(244,241,236,0.07)";
        x.fill();
      }
    }
    grain(x, W, H, 0.035);
    return c.toDataURL("image/png");
  }
  function shade(hex, k) {
    const n = parseInt(hex.slice(1), 16);
    const ch = (v) => Math.round(v * k).toString(16).padStart(2, "0");
    return `#${ch(n >> 16 & 255)}${ch(n >> 8 & 255)}${ch(n & 255)}`;
  }
  function back(b = {}) {
    const [c, x] = canvas(W, H);
    x.fillStyle = GROUND;
    x.fillRect(0, 0, W, H);
    glow(x, 0.42);
    slot(x);
    if (b.dots?.length) fieldBack(x, b);
    else {
      const h = 86;
      const w = 1231 * (h / 464);
      mark(x, (W - w) / 2, H / 2 - h / 2 - 20, h);
      x.fillStyle = MUTE;
      x.textAlign = "center";
      x.font = `500 22px ${F.ui}`;
      x.fillText(b.line ?? "Learn it. Prove it.", W / 2, H / 2 + 72);
    }
    if (b.facts?.length) {
      x.textAlign = "center";
      x.font = `600 21px ${F.ui}`;
      x.fillStyle = "rgba(244,241,236,0.42)";
      x.fillText(b.facts.join("   \xB7   "), W / 2, H - 92);
    }
    grain(x, W, H, 0.035);
    return c.toDataURL("image/png");
  }
  function fieldBack(x, b) {
    const dots = b.dots;
    mark(x, 56, 150, 40);
    x.textAlign = "right";
    x.fillStyle = MUTE;
    x.font = `500 21px ${F.ui}`;
    x.fillText(b.line ?? "", W - 56, 178);
    if (b.count) {
      x.textAlign = "left";
      x.fillStyle = PAPER;
      x.font = `700 92px ${F.head}`;
      x.fillText(String(b.count.n), 52, 312);
      const nw = x.measureText(String(b.count.n)).width;
      x.font = `500 23px ${F.ui}`;
      x.fillStyle = MUTE;
      wrap(x, b.count.words, 300, 2).forEach((l2, i) => x.fillText(l2, 52 + nw + 18, 272 + i * 30));
    }
    const l = 56, t = 360, maxW = W - 112, maxH = 300;
    let cell = 26;
    const fits = (s) => Math.ceil(dots.length / Math.floor(maxW / s)) * s <= maxH;
    while (cell > 10 && !fits(cell)) cell -= 1;
    const cols = Math.floor(maxW / cell);
    const r = Math.max(3, cell * 0.34);
    dots.forEach((col, i) => {
      x.beginPath();
      x.arc(l + i % cols * cell + cell / 2, t + Math.floor(i / cols) * cell + cell / 2, r, 0, Math.PI * 2);
      x.fillStyle = col;
      x.fill();
    });
  }
  function strap() {
    const [c, x] = canvas(1536, 192);
    x.fillStyle = "#161616";
    x.fillRect(0, 0, 1536, 192);
    const h = 92;
    let l = 40;
    while (l < 1536) l += mark(x, l, (192 - h) / 2, h, "rgba(244,241,236,0.82)") + 90;
    return c.toDataURL("image/png");
  }

  // pass-entry.ts
  window.PluxPass = { front, back, strap, fontsReady };
})();
