# Decisions

The private repository has more than 25 decision records. These six explain the most. Each one names its cost, because every choice has one.

## 1. Split one program into services
**Before:** one Python process on a laptop did everything.
**Choice:** a gateway, an orchestrator, a speech service and a tool service, with fixed contracts between them.
**Gain:** each part restarts, moves and is watched on its own.
**Cost:** more parts to run, and a key for each connection.

## 2. Tools speak MCP
**Before:** the tools were Python functions inside the program, so the program had to stay on the Mac.
**Choice:** the Mac offers its tools over the Model Context Protocol, an open standard.
**Gain:** the orchestrator could move to a Linux server. The safety rules of a tool stay next to the data.
**Cost:** when the Mac sleeps, its tools are gone. A read-only copy, with its age in the answer, covers part of that.

## 3. A private network instead of an open port
**Choice:** every device joins one Tailscale network. An access list lets clients reach the gateway and nothing else.
**Gain:** nothing to scan from the internet, and no port forwarding on the router.
**Cost:** new connections depend on Tailscale's coordination service.

## 4. A second lock behind the network
**Choice:** every connection between services also carries a key of its own, compared in constant time. A service with a weak or missing setting does not start.
**Considered:** the access list alone (one mistake opens everything); mutual TLS (stronger, but certificates for two machines are more work than they are worth today).
**Cost:** one more secret per connection to create, store and rotate.

## 5. Risk classes in code
**Choice:** every action is read, sandbox, real change or never. One function decides. A model can ask for anything and grant itself nothing.
**Gain:** a mistake by the model, or a trick in an email it reads, ends at the same wall.
**Cost:** the assistant sometimes asks when a person would not.

## 6. AWS for what is not private, under $10 a month
**Choice:** Terraform manages a budget, a state bucket, a backup bucket for cleaned settings and an alarm. The budget is the first resource, and everything else depends on it.
**Gain:** real infrastructure as code. GitHub signs in with short-lived tokens and can only read.
**Cost:** AWS budgets send an e-mail and do not stop spending. Written and checked, not applied yet.
