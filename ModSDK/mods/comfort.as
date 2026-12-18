// comfort: small quality-of-life helpers.
//  - session clock (top centre): time played this session + time in the current zone + zone id
//  - PageUp / PageDown: go to the previous / next world of the menu list (needs the cheatmenu mod)
// Settings: SharedObject "modsdk_comfort".  Menu F8 > Confort.
_global.Comfort = {};
Comfort.clock = false;   // show the session clock
Comfort.keys = true;     // PageUp / PageDown world shortcuts
Comfort.t0 = 0;
Comfort.zt0 = 0;
Comfort.zid = "";
Comfort.cur = 0;         // index in CheatMenu.zIds of the last visited world (for the shortcuts)
Comfort.n = 0;

Comfort.save = function () {
    var so = SharedObject.getLocal("modsdk_comfort");
    so.data.clock = Comfort.clock;
    so.data.keys = Comfort.keys;
    so.flush();
};
Comfort.load = function () {
    var so = SharedObject.getLocal("modsdk_comfort");
    if (so.data.clock != undefined) {
        Comfort.clock = so.data.clock;
        Comfort.keys = so.data.keys;
    }
};
Comfort.setClock = function (b) {
    Comfort.clock = b;
    Comfort.save();
    if (Comfort.box) { Comfort.box._visible = b; }
};
Comfort.setKeys = function (b) { Comfort.keys = b; Comfort.save(); };

Comfort.fmt = function (ms) {
    var s = Math.floor(ms / 1000);
    var h = Math.floor(s / 3600);
    var m = Math.floor((s % 3600) / 60);
    var ss = s % 60;
    var o = "";
    if (h > 0) { o = h + ":"; if (m < 10) { o += "0"; } }
    o += m + ":";
    if (ss < 10) { o += "0"; }
    return o + ss;
};
Comfort.zone = function () {
    var sm = _level0.screenMng_mc;
    var z = sm.getScreenByType("zone");
    if (z) { return "" + z.oParams.id; }
    return "";
};
Comfort.build = function () {
    var b = ModAPI.newClip(ModAPI.top, "comfortclock", 330, 6);
    ModAPI.rect(b, 0, 0, 140, 24, 0x000000, 62);
    b.createTextField("t", 5, 0, 3, 140, 18);
    var f = new TextFormat();
    f.font = "Arial";
    f.size = 12;
    f.bold = true;
    f.color = 0xFFFFFF;
    f.align = "center";
    b.t.selectable = false;
    b.t.setNewTextFormat(f);
    b._visible = Comfort.clock;
    Comfort.box = b;
};
Comfort.tick = function () {
    Comfort.n++;
    if (Comfort.n % 15 != 0) { return; }
    var d = new Date();
    var now = d.getTime();
    var z = Comfort.zone();
    if (z != Comfort.zid) { Comfort.zid = z; Comfort.zt0 = now; }
    if (!Comfort.box) { Comfort.build(); }
    if (Comfort.clock) {
        var name = Comfort.zid;
        if (name == "") { name = "-"; }
        Comfort.box.t.text = Comfort.fmt(now - Comfort.t0) + "  |  " + Comfort.fmt(now - Comfort.zt0);
    }
};

// ---- world shortcuts
Comfort.index = function () {
    var ids = _global.CheatMenu.zIds;
    var i = 0;
    while (i < ids.length) {
        if (ids[i] == Comfort.zid) { return i; }
        i++;
    }
    return Comfort.cur;
};
Comfort.step = function (dir) {
    var cm = _global.CheatMenu;
    if (!cm || !cm.zIds) { return; }
    if (!cm.hasUser() || !_level0.screenMng_mc) { return; }
    var n = cm.zIds.length;
    var i = (Comfort.index() + dir + n) % n;
    Comfort.cur = i;
    cm.goWorld(i);
};
Comfort.onKey = function (code) {
    if (!Comfort.keys) { return; }
    if (code == 33) { Comfort.step(-1); }
    if (code == 34) { Comfort.step(1); }
};

Comfort.load();
var cd = new Date();
Comfort.t0 = cd.getTime();
Comfort.zt0 = Comfort.t0;
ModAPI.on("frame", Comfort.tick);
ModAPI.on("key", Comfort.onKey);
ModAPI.register({ name: "comfort", version: "1.0" });
