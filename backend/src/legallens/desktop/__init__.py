"""The Mac app (DT-4, DEC-109, DEC-113): one process that runs the server and the worker and shows them in a window.

`run` ties it together; `instance` allows one window at a time; `server` runs the API on a free local port; `checks`
says in plain words what is missing; `window` is the only module that touches macOS, and is imported only to open it.
"""
