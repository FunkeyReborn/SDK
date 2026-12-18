// daynight: configurable day / night cycle.
// The zone you are walking in is tinted according to the time of day (multiplied per colour channel, with a warm
// glow at sunrise and sunset). Only zones are tinted, never the HUD, the shops, the mini-games or the mod menu.
//
// Modes  (menu F8 > Ambiance):  0 off   1 PC clock   2 accelerated (a whole day lasts N real minutes)   3 fixed hour
// Settings are remembered between sessions (SharedObject "modsdk_daynight").
_global.DayNight = {};
DayNight.mode = 1;        // 0 off, 1 PC clock, 2 accelerated, 3 fixed hour
DayNight.fixed = 20;      // hour used by mode 3 (0..24)
DayNight.minutes = 8;     // real minutes for 24 game hours in mode 2
DayNight.strength = 85;   // 0..100: how strong the tint is
DayNight.hour = 12;       // current game hour (read only)
DayNight.h0 = 12;         // anchor of mode 2
DayNight.t0 = 0;
DayNight.n = 0;

// colour keys: hour -> per channel multiplier in % (r, g, b) and warm offset (red / green)
DayNight.KH = [0, 5, 6.5, 8, 12, 17, 18.5, 20, 21.5, 24];
DayNight.KR = [50, 54, 96, 100, 100, 100, 100, 64, 52, 50];
DayNight.KG = [58, 62, 76, 96, 100, 97, 70, 56, 58, 58];
DayNight.KB = [96, 100, 82, 95, 100, 90, 58, 86, 94, 96];
DayNight.KO = [0, 0, 12, 0, 0, 0, 14, 0, 0, 0];
DayNight.KP = [0, 0, 3, 0, 0, 0, 5, 0, 0, 0];

// ---- remember the settings
DayNight.save = function () {
    var so = SharedObject.getLocal("modsdk_daynight");
    so.data.mode = DayNight.mode;
    so.data.fixed = DayNight.fixed;
    so.data.minutes = DayNight.minutes;
    so.data.strength = DayNight.strength;
    so.flush();
};
DayNight.load = function () {
    var so = SharedObject.getLocal("modsdk_daynight");
    if (so.data.mode != undefined) {
        DayNight.mode = so.data.mode;
        DayNight.fixed = so.data.fixed;
        DayNight.minutes = so.data.minutes;
        DayNight.strength = so.data.strength;
    }
};

// ---- game hour for the current mode
DayNight.clock = function () {
    var d = new Date();
    return d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600;
};
DayNight.getHour = function () {
    if (DayNight.mode == 1) { return DayNight.clock(); }
    if (DayNight.mode == 2) {
        var d = new Date();
        var h = DayNight.h0 + (d.getTime() - DayNight.t0) / (DayNight.minutes * 60000) * 24;
        return h % 24;
    }
    return DayNight.fixed;
};
DayNight.anchor = function () {
    var d = new Date();
    DayNight.h0 = DayNight.hour;
    DayNight.t0 = d.getTime();
};
DayNight.setMode = function (m) {
    DayNight.mode = m;
    if (m == 2) { DayNight.anchor(); }
    DayNight.save();
};
DayNight.setMinutes = function (v) {
    DayNight.anchor();
    DayNight.minutes = Math.max(1, v);
    DayNight.save();
};
DayNight.setFixed = function (h) {
    DayNight.fixed = h;
    DayNight.save();
};
DayNight.setStrength = function (v) {
    DayNight.strength = v;
    DayNight.save();
};
// "08:30"
DayNight.timeStr = function (h) {
    var hh = Math.floor(h) % 24;
    var mm = Math.floor((h - Math.floor(h)) * 60);
    var s = "" + hh;
    if (hh < 10) { s = "0" + hh; }
    var m = "" + mm;
    if (mm < 10) { m = "0" + mm; }
    return s + ":" + m;
};

// ---- colour for an hour (strength applied): {ra, ga, ba, aa, rb, gb, bb, ab}
DayNight.ramp = function (keys, i, t) {
    return keys[i] + (keys[i + 1] - keys[i]) * t;
};
DayNight.transform = function (h) {
    var i = 0;
    while (i < 8 && h >= DayNight.KH[i + 1]) { i++; }
    var t = (h - DayNight.KH[i]) / (DayNight.KH[i + 1] - DayNight.KH[i]);
    var k = DayNight.strength / 100;
    var r = DayNight.ramp(DayNight.KR, i, t);
    var g = DayNight.ramp(DayNight.KG, i, t);
    var b = DayNight.ramp(DayNight.KB, i, t);
    var o = DayNight.ramp(DayNight.KO, i, t);
    var p = DayNight.ramp(DayNight.KP, i, t);
    return { ra: 100 + (r - 100) * k, ga: 100 + (g - 100) * k, ba: 100 + (b - 100) * k, aa: 100, rb: o * k, gb: p * k, bb: 0, ab: 0 };
};
// a sample colour (for the preview strip in the menu): a bright sky colour times the tint
DayNight.sample = function (h) {
    var o = DayNight.transform(h);
    var r = Math.round(150 * o.ra / 100 + o.rb);
    var g = Math.round(205 * o.ga / 100 + o.gb);
    var b = Math.round(255 * o.ba / 100);
    return Math.min(255, r) * 65536 + Math.min(255, g) * 256 + Math.min(255, b);
};

// ---- apply to the zones that are open (a zone screen has a grid_mc)
DayNight.paint = function (c, on, o) {
    var key = "off";
    if (on) { key = Math.round(o.ra) + ":" + Math.round(o.ga) + ":" + Math.round(o.ba) + ":" + Math.round(o.rb) + ":" + Math.round(o.gb); }
    if (c.dnKey == key) { return; }
    if (!on && c.dnKey == undefined) { return; }
    if (!c.dnCol) { c.dnCol = new Color(c); }
    if (on) { c.dnCol.setTransform(o); }
    else { c.dnCol.setTransform({ ra: 100, ga: 100, ba: 100, aa: 100, rb: 0, gb: 0, bb: 0, ab: 0 }); }
    c.dnKey = key;
};
DayNight.tick = function () {
    DayNight.n++;
    DayNight.hour = DayNight.getHour();
    if (DayNight.n % 3 != 0) { return; }
    var sm = _level0.screenMng_mc;
    if (!sm) { return; }
    var sa = sm.screen_array;
    var on = (DayNight.mode > 0 && DayNight.strength > 0);
    var o = DayNight.transform(DayNight.hour);
    var i = 0;
    while (i < sa.length) {
        // screen.container = root of Zone.swf, its .container holds the map, the objects and the Funkeys
        var c = sa[i].container.container;
        if (c.grid_mc) { DayNight.paint(c, on, o); }
        i++;
    }
};

DayNight.load();
DayNight.hour = DayNight.clock();
if (DayNight.mode == 2) { DayNight.anchor(); }
ModAPI.on("frame", DayNight.tick);
ModAPI.register({ name: "daynight", version: "1.0" });
