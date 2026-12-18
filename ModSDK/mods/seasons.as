// seasons: seasonal and event decorations over the zone you are walking in.
// Modes  (menu F8 > Seasons):  0 off   1 auto (follows your PC calendar)   2..9 force one scene:
//   winter, spring, summer, autumn, halloween, christmas, valentine, new year
// Auto: New Year (Dec 31 - Jan 1), Valentine (Feb 12-15), Halloween (Oct 24 - Nov 1), Christmas (Dec 15-26),
//       otherwise the season of the month (Dec-Feb winter, Mar-May spring, Jun-Aug summer, Sep-Nov autumn).
// Everything is drawn with the drawing API (falling leaves, petals, snow, hearts, confetti, fireflies, bats,
// string lights) in a layer inside the zone, under the weather layer. Never over the HUD, shops or the menu.
// Settings: SharedObject "modsdk_seasons".
_global.Seasons = {};
Seasons.mode = 1;
Seasons.density = 60;    // 0..100
Seasons.tint = true;     // light colour wash matching the scene
Seasons.eff = 0;         // scene really shown, 0 = none, 1..8
Seasons.n = 0;
Seasons.MAXP = 80;
Seasons.NAMES = ["Désactivé", "Auto (date du PC)", "Hiver", "Printemps", "Été", "Automne", "Halloween", "Noël", "Saint-Valentin", "Nouvel An"];
Seasons.SCENES = ["", "Hiver", "Printemps", "Été", "Automne", "Halloween", "Noël", "Saint-Valentin", "Nouvel An"];
// per scene: particle kind (0 snow, 1 leaf, 2 petal, 3 heart, 4 confetti, 5 firefly), tint colour, tint alpha
Seasons.KIND = [0, 0, 2, 5, 1, 1, 0, 3, 4];
Seasons.TCOL = [0, 0x7fb4ff, 0xffb6d9, 0xffd24a, 0xff8c1a, 0x6a2bb0, 0xff4d4d, 0xff6fa5, 0x3b3bd9];
Seasons.TALP = [0, 10, 5, 9, 12, 18, 5, 8, 8];
Seasons.PAL = [[], [0xffffff], [0xffc2dc, 0xffa6cb, 0xfff0f6], [0xfff7a0], [0xe8731a, 0xd9461e, 0xf0b429, 0xb5531a], [0xe8731a, 0xf08a24, 0x8a4bc9, 0x3d2a52], [0xffffff], [0xff4d79, 0xff7aa0, 0xe8326b], [0xff4d4d, 0x4dc3ff, 0xffd24a, 0x7bd96a, 0xc77bff]];

Seasons.save = function () {
    var so = SharedObject.getLocal("modsdk_seasons");
    so.data.mode = Seasons.mode;
    so.data.density = Seasons.density;
    so.data.tint = Seasons.tint;
    so.flush();
};
Seasons.load = function () {
    var so = SharedObject.getLocal("modsdk_seasons");
    if (so.data.mode != undefined) {
        Seasons.mode = so.data.mode;
        Seasons.density = so.data.density;
        Seasons.tint = so.data.tint;
    }
};
Seasons.setMode = function (m) { Seasons.mode = m; Seasons.save(); Seasons.eff = Seasons.resolve(); };
Seasons.setDensity = function (v) { Seasons.density = v; Seasons.save(); };
Seasons.setTint = function (b) { Seasons.tint = b; Seasons.save(); };

// scene for today (1..8)
Seasons.auto = function () {
    var d = new Date();
    var mo = d.getMonth() + 1;
    var da = d.getDate();
    if ((mo == 12 && da == 31) || (mo == 1 && da == 1)) { return 8; }
    if (mo == 2 && da >= 12 && da <= 15) { return 7; }
    if ((mo == 10 && da >= 24) || (mo == 11 && da == 1)) { return 5; }
    if (mo == 12 && da >= 15 && da <= 26) { return 6; }
    if (mo == 12 || mo <= 2) { return 1; }
    if (mo <= 5) { return 2; }
    if (mo <= 8) { return 3; }
    return 4;
};
Seasons.resolve = function () {
    if (Seasons.mode == 0) { return 0; }
    if (Seasons.mode == 1) { return Seasons.auto(); }
    return Seasons.mode - 1;
};

// ---- draw one particle shape of a kind into clip f (s = size)
Seasons.shape = function (f, kind, s, col) {
    f.clear();
    if (kind == 0) {
        f.beginFill(col, 100);
        f.moveTo(-s, 0); f.curveTo(-s, -s, 0, -s); f.curveTo(s, -s, s, 0);
        f.curveTo(s, s, 0, s); f.curveTo(-s, s, -s, 0);
        f.endFill();
    } else if (kind == 1) {
        f.beginFill(col, 100);
        f.moveTo(0, -s * 1.6); f.curveTo(s * 1.2, -s * 0.4, 0, s * 1.6); f.curveTo(-s * 1.2, -s * 0.4, 0, -s * 1.6);
        f.endFill();
        f.lineStyle(1, 0x000000, 25);
        f.moveTo(0, -s * 1.4); f.lineTo(0, s * 1.8);
    } else if (kind == 2) {
        f.beginFill(col, 100);
        f.moveTo(0, -s); f.curveTo(s * 1.3, -s * 0.5, 0, s); f.curveTo(-s * 1.3, -s * 0.5, 0, -s);
        f.endFill();
    } else if (kind == 3) {
        f.beginFill(col, 100);
        f.moveTo(0, s * 0.9);
        f.curveTo(-s * 1.5, -s * 0.1, -s * 0.9, -s * 0.8);
        f.curveTo(-s * 0.3, -s * 1.2, 0, -s * 0.5);
        f.curveTo(s * 0.3, -s * 1.2, s * 0.9, -s * 0.8);
        f.curveTo(s * 1.5, -s * 0.1, 0, s * 0.9);
        f.endFill();
    } else if (kind == 4) {
        f.beginFill(col, 100);
        f.moveTo(-s, -s * 0.5); f.lineTo(s, -s * 0.5); f.lineTo(s, s * 0.5); f.lineTo(-s, s * 0.5); f.lineTo(-s, -s * 0.5);
        f.endFill();
    } else {
        // firefly: soft glow = three stacked discs
        var g = 0;
        while (g < 3) {
            var r = s * (3 - g);
            f.beginFill(col, 14 + g * 22);
            f.moveTo(-r, 0); f.curveTo(-r, -r, 0, -r); f.curveTo(r, -r, r, 0);
            f.curveTo(r, r, 0, r); f.curveTo(-r, r, -r, 0);
            f.endFill();
            g++;
        }
    }
};

// a bat silhouette (wings flap by squashing the clip vertically)
Seasons.bat = function (f) {
    f.clear();
    f.beginFill(0x1a1024, 100);
    f.moveTo(0, -3);
    f.curveTo(8, -13, 24, -6); f.curveTo(17, -3, 15, 3); f.curveTo(10, 0, 5, 5); f.curveTo(2, 3, 0, 6);
    f.curveTo(-2, 3, -5, 5); f.curveTo(-10, 0, -15, 3); f.curveTo(-17, -3, -24, -6); f.curveTo(-8, -13, 0, -3);
    f.endFill();
};

// ---- build the layer for a zone container
Seasons.build = function (c, sc) {
    c.se_mc.removeMovieClip();
    c.seScene = sc;
    if (sc == 0) { return; }
    var w = c.createEmptyMovieClip("se_mc", 98900);
    var ex = 0;
    if (ModAPI.ex > 0) { ex = ModAPI.ex; }
    w.x0 = -ex - 60;
    w.x1 = 800 + ex + 60;
    w.tintMc = w.createEmptyMovieClip("tint", 1);
    ModAPI.rect(w.tintMc, w.x0, 0, w.x1 - w.x0, 600, Seasons.TCOL[sc], 100);
    w.tintMc._alpha = 0;
    var kind = Seasons.KIND[sc];
    var pal = Seasons.PAL[sc];
    w.ps = [];
    var i = 0;
    while (i < Seasons.MAXP) {
        var f = w.createEmptyMovieClip("p" + i, 10 + i);
        var s = 2 + Math.random() * 2;
        if (kind == 1 || kind == 2) { s = 3 + Math.random() * 3; }
        if (kind == 3) { s = 4 + Math.random() * 4; }
        if (kind == 4) { s = 3 + Math.random() * 2.5; }
        if (kind == 5) { s = 1.2 + Math.random() * 1.2; }
        Seasons.shape(f, kind, s, pal[i % pal.length]);
        f.kind = kind;
        f.vy = 0.8 + Math.random() * 1.6;
        if (kind == 3) { f.vy = -(0.8 + Math.random() * 1.2); }
        if (kind == 5) { f.vy = 0; }
        f.ph = Math.random() * 6.28;
        f.sw = 0.5 + Math.random() * 1.2;
        f.spin = (Math.random() - 0.5) * 8;
        f._x = w.x0 + Math.random() * (w.x1 - w.x0);
        f._y = Math.random() * 600;
        f._rotation = Math.random() * 360;
        w.ps.push(f);
        i++;
    }
    if (sc == 5) {
        w.bats = [];
        i = 0;
        while (i < 5) {
            var b = w.createEmptyMovieClip("b" + i, 500 + i);
            Seasons.bat(b);
            var bs = 60 + Math.random() * 50;
            b._xscale = bs;
            b._yscale = bs;
            b.vx = (1.6 + Math.random() * 1.8) * (i % 2 == 0 ? 1 : -1);
            b.base = 60 + Math.random() * 280;
            b.ph = Math.random() * 6.28;
            b.sx = b._xscale;
            b._x = w.x0 + Math.random() * (w.x1 - w.x0);
            w.bats.push(b);
            i++;
        }
    }
    if (sc == 6) {
        // string of lights hanging along the top
        w.lights = [];
        var ln = w.createEmptyMovieClip("wire", 600);
        var nb = 16;
        var span = w.x1 - w.x0;
        ln.lineStyle(2, 0x1d3a1d, 100);
        i = 0;
        while (i <= nb) {
            var lx = w.x0 + span * i / nb;
            var ly = 10 + 14 * Math.abs(Math.sin(i * 3.14159 / 2));
            if (i == 0) { ln.moveTo(lx, ly); } else { ln.lineTo(lx, ly); }
            i++;
        }
        var lc = [0xff3b3b, 0x3bff6b, 0xffd23b, 0x3bb4ff];
        i = 0;
        while (i < nb) {
            var l = w.createEmptyMovieClip("l" + i, 610 + i);
            var lx2 = w.x0 + span * (i + 0.5) / nb;
            l._x = lx2;
            l._y = 12 + 14 * Math.abs(Math.sin((i + 0.5) * 3.14159 / 2)) + 5;
            l.beginFill(lc[i % 4], 100);
            l.moveTo(-4, 0); l.curveTo(-4, -5, 0, -5); l.curveTo(4, -5, 4, 0); l.curveTo(4, 7, 0, 8); l.curveTo(-4, 7, -4, 0);
            l.endFill();
            l.i = i;
            w.lights.push(l);
            i++;
        }
    }
};

// ---- one frame of one layer
Seasons.step = function (c, sc) {
    var w = c.se_mc;
    if (!w) { return; }
    w._x = -c._x;
    w._y = -c._y;
    var ta = 0;
    if (Seasons.tint) { ta = Seasons.TALP[sc]; }
    w.tintMc._alpha += (ta - w.tintMc._alpha) * 0.1;
    var np = Math.round(Seasons.MAXP * (0.1 + 0.9 * Seasons.density / 100));
    var span = w.x1 - w.x0;
    var i = 0;
    while (i < w.ps.length) {
        var f = w.ps[i];
        if (i >= np) { f._visible = false; }
        else {
            f._visible = true;
            f.ph += 0.04;
            if (f.kind == 5) {
                // firefly: slow drifting loop and pulsing glow
                f._x += Math.sin(f.ph * 0.7) * 0.8;
                f._y += Math.cos(f.ph * 0.9) * 0.6;
                f._alpha = 25 + 75 * (0.5 + 0.5 * Math.sin(f.ph * 2.3));
            } else {
                f._y += f.vy;
                f._x += Math.sin(f.ph) * f.sw;
                if (f.kind == 1 || f.kind == 2 || f.kind == 4) { f._rotation += f.spin; }
                if (f.kind == 4) { f._xscale = 40 + 60 * Math.abs(Math.sin(f.ph * 2)); }
                if (f.kind == 3) { f._alpha = 70; }
            }
            if (f.vy > 0 && f._y > 606) { f._y = -8; f._x = w.x0 + Math.random() * span; }
            if (f.vy < 0 && f._y < -8) { f._y = 606; f._x = w.x0 + Math.random() * span; }
            if (f._x > w.x1) { f._x -= span; }
            if (f._x < w.x0) { f._x += span; }
        }
        i++;
    }
    if (w.bats) {
        i = 0;
        while (i < w.bats.length) {
            var b = w.bats[i];
            b.ph += 0.3;
            b._x += b.vx;
            b._y = b.base + Math.sin(b.ph * 0.25) * 22;
            b._yscale = b.sx * (0.45 + 0.55 * Math.abs(Math.sin(b.ph)));
            if (b._x > w.x1 + 40) { b._x = w.x0 - 40; b.base = 60 + Math.random() * 280; }
            if (b._x < w.x0 - 40) { b._x = w.x1 + 40; b.base = 60 + Math.random() * 280; }
            i++;
        }
    }
    if (w.lights) {
        i = 0;
        while (i < w.lights.length) {
            var l = w.lights[i];
            l._alpha = ((Seasons.n + l.i * 9) % 60 < 38) ? 100 : 35;
            i++;
        }
    }
};

Seasons.tick = function () {
    Seasons.n++;
    if (Seasons.n % 60 == 0) { Seasons.eff = Seasons.resolve(); }
    var sm = _level0.screenMng_mc;
    if (!sm) { return; }
    var sa = sm.screen_array;
    var i = 0;
    while (i < sa.length) {
        var c = sa[i].container.container;
        if (c.grid_mc) {
            if (c.seScene != Seasons.eff) { Seasons.build(c, Seasons.eff); }
            Seasons.step(c, Seasons.eff);
        }
        i++;
    }
};

Seasons.load();
Seasons.eff = Seasons.resolve();
ModAPI.on("frame", Seasons.tick);
ModAPI.register({ name: "seasons", version: "1.0" });
