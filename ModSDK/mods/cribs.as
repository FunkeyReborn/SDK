// cribs: several houses (cribs) per profile.
// Each house is stored in the profile itself (node <modsdk-cribs> of the profile XML, so it is saved with the profile
// and follows it); the game only ever sees the active house in <bitty-crib>. Switching copies the house in / out and
// fixes the "used" counters of the items in the inventory.  Menu F8 > Maisons.
_global.Cribs = {};
Cribs.MAX = 6;
Cribs.doc = new XML();

Cribs.live = function () {
    var u = _level0.User;
    if (!u || !u.data_xml) { return null; }
    return ModAPI.child(u.data_xml, "bitty-crib");
};
Cribs.store = function (make) {
    var u = _level0.User;
    if (!u || !u.data_xml) { return null; }
    var s = ModAPI.child(u.data_xml, "modsdk-cribs");
    if (!s && make) {
        var live = Cribs.live();
        if (!live) { return null; }
        s = Cribs.doc.createElement("modsdk-cribs");
        s.attributes.active = "0";
        u.data_xml.appendChild(s);
        var slot = Cribs.doc.createElement("slot");
        slot.attributes.n = "0";
        slot.attributes.name = "Maison 1";
        s.appendChild(slot);
        Cribs.copyKids(live, slot);
    }
    return s;
};
Cribs.slot = function (n) {
    var s = Cribs.store(false);
    if (!s) { return null; }
    var c = s.childNodes;
    var i = 0;
    while (i < c.length) {
        if (c[i].attributes.n == ("" + n)) { return c[i]; }
        i++;
    }
    return null;
};
Cribs.active = function () {
    var s = Cribs.store(false);
    if (!s) { return 0; }
    return Number(s.attributes.active);
};
Cribs.ready = function () { return Cribs.store(true) != null; };

// replace the children of dst by clones of the children of src
Cribs.copyKids = function (src, dst) {
    while (dst.firstChild) { dst.firstChild.removeNode(); }
    var c = src.childNodes;
    var i = 0;
    while (i < c.length) {
        dst.appendChild(c[i].cloneNode(true));
        i++;
    }
};

// id -> how many times it is placed in a crib
Cribs.counts = function (crib) {
    var o = {};
    var screens = ModAPI.child(crib, "screens");
    var sc = screens.childNodes;
    var i = 0;
    while (i < sc.length) {
        var items = ModAPI.child(sc[i], "items");
        if (items) {
            var it = items.childNodes;
            var j = 0;
            while (j < it.length) {
                var id = it[j].attributes.id;
                if (o[id] == undefined) { o[id] = 0; }
                o[id]++;
                j++;
            }
        }
        i++;
    }
    return o;
};
Cribs.fixUsed = function (a, b) {
    var u = _level0.User;
    var menu = ModAPI.child(u.data_xml, "menu");
    var items = ModAPI.child(menu, "items");
    if (!items) { return; }
    var c = items.childNodes;
    var i = 0;
    while (i < c.length) {
        var id = c[i].attributes.id;
        if (a[id] != undefined || b[id] != undefined) {
            var n = b[id];
            if (n == undefined) { n = 0; }
            var tot = Number(c[i].attributes.total);
            if (n > tot) { n = tot; }
            c[i].attributes.used = "" + n;
        }
        i++;
    }
};

Cribs.reopen = function () {
    var sm = _level0.screenMng_mc;
    if (!sm) { return; }
    var cur = sm.getScreenByType("crib");
    if (cur) {
        sm.closeScreen(cur);
        sm.openNewScreen("crib");
    }
};

// ---- API used by the menu
Cribs.name = function (n) {
    var s = Cribs.slot(n);
    if (!s) { return ""; }
    return s.attributes.name;
};
Cribs.count = function () {
    var n = 0;
    var i = 0;
    while (i < Cribs.MAX) {
        if (Cribs.slot(i)) { n++; }
        i++;
    }
    return n;
};
Cribs.go = function (n) {
    if (!Cribs.ready()) { return false; }
    var live = Cribs.live();
    var to = Cribs.slot(n);
    if (!to) { return false; }
    var cur = Cribs.active();
    if (cur == n) { return true; }
    var from = Cribs.slot(cur);
    if (from) { Cribs.copyKids(live, from); }
    var before = Cribs.counts(live);
    Cribs.copyKids(to, live);
    Cribs.fixUsed(before, Cribs.counts(live));
    Cribs.store(false).attributes.active = "" + n;
    ModAPI.saveProfile();
    Cribs.reopen();
    return true;
};
// new empty house in slot n (same walls / floor as the current house, no furniture); then goes there
Cribs.create = function (n) {
    if (!Cribs.ready()) { return false; }
    if (Cribs.slot(n)) { return false; }
    var live = Cribs.live();
    var s = Cribs.store(false);
    var slot = Cribs.doc.createElement("slot");
    slot.attributes.n = "" + n;
    slot.attributes.name = "Maison " + (n + 1);
    s.appendChild(slot);
    Cribs.copyKids(live, slot);
    var screens = ModAPI.child(slot, "screens");
    var sc = screens.childNodes;
    var i = 0;
    while (i < sc.length) {
        var items = ModAPI.child(sc[i], "items");
        if (items) { items.removeNode(); }
        i++;
    }
    return Cribs.go(n);
};
// copy of the current house into a free slot
Cribs.dup = function () {
    if (!Cribs.ready()) { return -1; }
    var n = 0;
    while (n < Cribs.MAX && Cribs.slot(n)) { n++; }
    if (n >= Cribs.MAX) { return -1; }
    var live = Cribs.live();
    var s = Cribs.store(false);
    var slot = Cribs.doc.createElement("slot");
    slot.attributes.n = "" + n;
    slot.attributes.name = "Maison " + (n + 1);
    s.appendChild(slot);
    Cribs.copyKids(live, slot);
    ModAPI.saveProfile();
    return n;
};
// delete a house: it is NOT lost, it goes to the trash (<trash> in the same profile, never emptied by the mod)
Cribs.trash = function () {
    var s = Cribs.store(true);
    if (!s) { return null; }
    var c = s.childNodes;
    var i = 0;
    while (i < c.length) {
        if (c[i].nodeName == "trash") { return c[i]; }
        i++;
    }
    var t = Cribs.doc.createElement("trash");
    s.appendChild(t);
    return t;
};
Cribs.trashCount = function () {
    var t = Cribs.trash();
    if (!t) { return 0; }
    return t.childNodes.length;
};
Cribs.remove = function (n) {
    if (!Cribs.ready()) { return false; }
    if (n == Cribs.active() || Cribs.count() <= 1) { return false; }
    var s = Cribs.slot(n);
    if (!s) { return false; }
    var t = Cribs.trash();
    var d = new Date();
    s.attributes.from = "" + n;
    s.attributes.deleted = "" + d.getTime();
    t.appendChild(s.cloneNode(true));
    s.removeNode();
    ModAPI.saveProfile();
    return true;
};
// put the most recently deleted house back (in its old slot if free, else the first free one)
Cribs.restore = function () {
    if (!Cribs.ready()) { return -1; }
    var t = Cribs.trash();
    if (!t || t.childNodes.length == 0) { return -1; }
    var node = t.lastChild;
    var n = Number(node.attributes.from);
    if (Cribs.slot(n) || n < 0 || n >= Cribs.MAX) {
        n = 0;
        while (n < Cribs.MAX && Cribs.slot(n)) { n++; }
        if (n >= Cribs.MAX) { return -1; }
    }
    var slot = node.cloneNode(true);
    slot.attributes.n = "" + n;
    slot.attributes.from = undefined;
    slot.attributes.deleted = undefined;
    Cribs.store(false).appendChild(slot);
    node.removeNode();
    ModAPI.saveProfile();
    return n;
};

ModAPI.register({ name: "cribs", version: "1.0" });
