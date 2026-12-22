# Server plugins

A mod can come with **server code**: a small Python file that the local server ([FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer),
or the server built into the FunkeyReborn launcher) loads, and a client side in your mod that talks to it with `ModAPI.net`.
Use it for anything players should share: a scoreboard, a daily gift, server-wide messages, a mini-game referee…

Contents: [How it fits together](#how-it-fits-together) · [The client: ModAPI.net](#the-client-modapi-net) · [The server: a Plugin](#the-server-a-plugin) ·
[The PluginAPI](#the-pluginapi) · [Where plugins go](#where-plugins-go) · [Testing](#testing) · [Limits](#limits)

## How it fits together

```
your mod (AS2, in the game)                          your plugin (Python, on the server)
  ModAPI.net.send("40", "<hello/>")  ───────────►   Plugin.on_message(sess, "hello", el, bid, raw)
  ModAPI.net.on("40", "hello", fn)   ◄───────────   self.api.reply(sess, bid, '<hello who="Léo"/>')
```

The game talks to the server with small XML messages (the *Arkone* protocol). Each message is addressed to a **plugin id**
(a number). The ids below 30 belong to the game itself (`2` chat, `7` profile and galaxy, `10` trunk, `12` Lillytadd/Dominoes): **use 30 to 99
for your own**. Two plugins with the same id cannot both load: pick an unusual one and say it in your README.

## The client: ModAPI.net

| Call | Returns | Notes |
|---|---|---|
| `ModAPI.net.send(pluginId, xmlString, bid)` | `true` / `false` | sends `xmlString` (one XML element, e.g. `"<hello/>"`) to the plugin. `bid` is a channel number as a string, default `"0"`; the reply comes back on the same one. `false` = not connected |
| `ModAPI.net.on(pluginId, tag, fn)` | – | `fn(node, bid)` runs when the server sends `<tag …/>` from that plugin; `node.attributes.x` are the attributes, `node.childNodes` the children |
| `ModAPI.net.online()` | `true` / `false` | the game is connected to a server |

The event `net` is emitted once, when the connection object of the game exists and the hook is in place. You can register `ModAPI.net.on` handlers
before that: they are kept.

```js
// shows who answered, when you press F9
ModAPI.net.on("40", "hello", function (node, bid) {
    ModAPI.log("hello from the server: " + node.attributes.who + ", time " + node.attributes.n);
});
ModAPI.on("key", function (code) {
    if (code == 120) { ModAPI.net.send("40", "<hello/>", "0"); }
});
```

Notes: the player must be logged in on a server (host, join or dedicated: see the multiplayer chapter of the FunkeyReborn docs). In single player
with no server, `send` returns `false` and nothing happens, so a mod should work without its server part.

## The server: a Plugin

```python
from fkplugins import Plugin, esc

class Hello(Plugin):
    id = '40'                      # numeric id, 30-99
    tags = ('hello',)              # the XML tags this plugin answers

    def __init__(self, api):
        super().__init__(api)
        self.counts = api.load()   # JSON kept in the server data folder

    def on_message(self, sess, tag, el, bid, raw):
        who = self.api.name(sess)
        self.counts[who] = self.counts.get(who, 0) + 1
        self.api.save(self.counts)
        self.api.reply(sess, bid, '<hello who="%s" n="%d"/>' % (esc(who), self.counts[who]))
```

| Member | When it is called |
|---|---|
| `on_message(sess, tag, el, bid, raw)` | a player sent one of your `tags` to your id. `el` is the parsed `xml.etree` element, `raw` the original text |
| `on_login(sess)` | a player logged in (account or guest) |
| `on_close(sess)` | a player's connection closed |

A plugin that raises an exception is logged and ignored for that message: it cannot crash the server. A file with a syntax error is skipped with
a line in the log. **Always escape text you put in XML** with `esc()` and **never trust what a client sends** (check lengths and types).

## The PluginAPI

`self.api` is everything a plugin may use:

| Call | |
|---|---|
| `api.reply(sess, bid, inner)` | sends `<hID_BID>inner</hID_BID>` to one player |
| `api.broadcast(bid, inner, skip=None)` | the same to every logged-in player (except `skip`) |
| `api.players()` | list of the logged-in sessions |
| `api.name(sess)` / `api.uid(sess)` | the player's name / id (as text) |
| `api.find(name)` | the session of that player (not case sensitive) or `None` |
| `api.load(default=None)` / `api.save(data)` | read / write your JSON file (`<data>/plugin_data/plugin_ID.json`) |
| `api.log(...)` | a line in the server log |

## Where plugins go

* **FunkeyServer**: a `.py` file in `plugins\` (next to `funkeyserver.py`), in `<data>\plugins`, or any folder given with `--plugins DIR`
  (repeatable). Restart the server.
* **FunkeyReborn launcher** (host / dedicated): `FunkeyReborn\server_plugins\`, and `server\` inside every mod folder (`FunkeyReborn\mods\<id>\server\*.py`
  and `Mods\<id>\server\*.py`). A mod therefore ships its server part in the same folder: `py fk.py pack` includes it.
* **From the SDK**: `py cli\fk.py serve --mods C:\mymods` starts FunkeyServer with every `<mod>\server` of that folder.

The examples [`hello.py`](https://github.com/FunkeyReborn/FunkeyServer/tree/main/examples/plugins) (counter) and `shout.py` (server-wide message) are in the FunkeyServer
repository.

## Testing

`py cli\fk.py test C:\mymods\<id>` checks the mod, then starts FunkeyServer with your plugins, logs a guest in and stops: you see
`loaded <Plugin> (id 40, tags hello)` or the error. It does not need the game. To test a conversation, start two clients (the game, or a few lines of
socket code as in `FunkeyServer\tests\test_plugins.py`).

## Limits

* The mod language has no `try/catch`: always test `ModAPI.net.online()` or the return value of `send`.
* One message = one XML element. Keep messages small (a few hundred bytes); the protocol is meant for chat-sized data.
* The server never runs code sent by a client; plugins are installed by the **server owner** only. Install only plugins you have read.
* Plugins ids 2, 7, 10 and 12 are refused; the original servers of the game use other ids too: if a client of the *real* game connects, unknown ids are ignored.
