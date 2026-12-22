# shout_mod

Example of a mod with a server plugin: **F7** sends a message to everybody connected to the same server.

* `shout_mod.as` – the client (`ModAPI.net.send` / `ModAPI.net.on`)
* `server/shout.py` – the plugin (id 41) loaded by FunkeyServer or the FunkeyReborn launcher

```
py cli\fk.py check examples\shout_mod     # no game needed
py cli\fk.py test  examples\shout_mod     # also starts FunkeyServer with the plugin
py cli\fk.py serve --mods examples        # run a server with it
```
See `docs/08-server-plugins.md`.
