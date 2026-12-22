// zone_diary - a complete small mod you can copy: window + hotkey + saved setting + game hooks.
//
//  * F9 opens / closes a little window (it is drawn with the SDK's UI toolkit, like the F8 menu)
//  * it counts the zones you walk into and the coins you earn during this session
//  * one switch ("Message on each zone"), remembered between launches
//
// Install:  copy this file to a mods folder, run  py cli\fk.py build --mods <folder>  (or FunkeyReborn\Rebuild_mods.bat --mods <folder>), play.
// (build.py compiles every mods\*.as to Game\mods\*.swf and adds it to Game\mods\mods.txt)

_global.Diary = {};
Diary.zones = 0;        // zones entered this session
Diary.last = "";        // id of the last zone
Diary.earned = 0;       // coins earned (positive changes of the balance only)
Diary.balance = -1;     // last balance seen
Diary.announce = true;  // setting

// ---- settings: Flash "SharedObject" = a tiny file kept by the player (Ruffle: browser storage of the launcher)
Diary.load = function () {
    var so = SharedObject.getLocal("modsdk_diary");
    if (so.data.announce != undefined) { Diary.announce = so.data.announce; }
};
Diary.save = function () {
    var so = SharedObject.getLocal("modsdk_diary");
    so.data.announce = Diary.announce;
    so.flush();
};

// ---- game hooks: before / after a method of the game's own classes
// CScreenMng.openNewScreen("zone", {id:"lava", ...}) is what the game calls every time you change zone
ModAPI.hook(_global.CScreenMng.prototype, "openNewScreen", null, function (self, result, id, params) {
    if (id == "zone" && params.id != undefined && params.id != Diary.last) {
        Diary.last = params.id;
        Diary.zones++;
        Diary.refresh();
        if (Diary.announce) { CheatMenu.toast("Zone : " + params.id, UI.C.ok); }
    }
});
// the "balance" event is fired by the SDK each time User.setBalance runs (coins and coconuts)
ModAPI.on("balance", function (amount, currency) {
    if (currency == "coins") {
        if (Diary.balance >= 0 && amount > Diary.balance) { Diary.earned += amount - Diary.balance; }
        Diary.balance = amount;
        Diary.refresh();
    }
});

// ---- window
Diary.refresh = function () {
    if (!Diary.win) { return; }
    Diary.tZones.text = "" + Diary.zones;
    Diary.tCoins.text = "+" + Diary.earned;
    Diary.tLast.text = Diary.last;
};
Diary.build = function () {
    var win = UI.window(ModAPI.top, "diarywin", 20, 40, 520, 300, 150);   // (parent, name, x, y, w, h, sidebar width)
    Diary.win = win;
    win.place();                                      // docks it to the screen edge (win.dock = "left" / "right")
    UI.label(win.side, "ttl", 20, 20, 120, "Zone diary", 15, UI.C.text, true, "left");
    UI.label(win.side, "sub", 20, 40, 120, "example mod", 10, UI.C.muted, false, "left");

    var g = UI.group(win.content, "g", 24, 30, 330, "THIS SESSION");   // a card with rows
    var r = g.row("Zones entered", "", "zones");
    Diary.tZones = UI.label(r, "v", 200, 9, 110, "0", 14, UI.C.accent2, true, "right");
    r = g.row("Coins earned", "", "coins");
    Diary.tCoins = UI.label(r, "v", 200, 9, 110, "+0", 14, UI.C.accent2, true, "right");
    r = g.row("Last zone", "", "zone");
    Diary.tLast = UI.label(r, "v", 200, 9, 110, "-", 14, UI.C.accent2, true, "right");
    g.finish();                                       // draws the card behind the rows

    var g2 = UI.group(win.content, "g2", 24, 196, 330, "");
    r = g2.row("Message on each zone", "", "toast");
    UI.toggle(r, "t", 268, 11, Diary.announce, function (on) { Diary.announce = on; Diary.save(); });
    g2.finish();
};

ModAPI.on("key", function (code) {
    if (code == 120) {                                // 120 = F9  (Key codes: F8 = 119, F10 = 121)
        if (!Diary.win) { Diary.build(); Diary.refresh(); }
        else { Diary.win.toggle(); }
    }
});

Diary.load();
ModAPI.register({ name: "zone_diary", version: "1.0" });
