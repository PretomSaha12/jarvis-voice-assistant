# What could go wrong

| Risk | What stops it | What is left |
|---|---|---|
| Somebody scans the home from the internet | No public port and no port forwarding | A fault in the private network's own software |
| A lost phone | One key per device, so one key is removed and the others go on | The time until it is noticed |
| A wrong line in the network's access list | The second lock: a key for each connection between services | A device that is already let in is trusted with what its own key opens |
| A service started with a bad setting | It refuses to start: no wildcard address, no short key, no shared key | |
| An email or web page tells the model to act | Text that was read can never start an action ([policy](../policy/risk.py)) | It can still make an answer wrong |
| The model claims something it did not do | Changes are made and reported by code; a check looks for false claims | The check misses some |
| Code written by the model is harmful | A sandbox with no network, a spare identity and limits on memory, disk and time | A fault in the Linux kernel |
| A bad update | Tests before it, a health check after it, one command back | |
| A leaked cloud key (designed, not applied yet) | GitHub holds none. The server's identity can only add files and send one number | Its key has to be rotated by hand |
| Private words in monitoring | Only timings and fixed labels leave the services | |

## What this repository leaves out

Addresses, machine names, the network's access list, runbooks with real values, session notes, and everything personal. Addresses and ports in the files here are examples.
