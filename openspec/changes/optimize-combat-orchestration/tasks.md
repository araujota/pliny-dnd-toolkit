## 1. Design and implementation
- [x] 1.1 Implement compact single-snapshot combat context; verify test_combat_context.
- [x] 1.2 Implement conditional turn plans and explicit NPC sequence using original dice/receipts; verify test_combat_plan_*.
- [x] 1.3 Add deterministic group hazard; verify test_group_hazard_*.
- [x] 1.4 Enforce new sealed window ownership and retry; verify test_host_combat_scope_* and host guard regression tests.

## 2. Agent guidance and evaluation
- [x] 2.1 Update canonical skill and mirrors, catalog and docs; verify sync_agent_skills and document_operations checks.
- [x] 2.2 Measure fresh baseline and candidate direct DM trials with equivalent outcomes; report calls, bytes and local elapsed time.
- [ ] 2.3 Run relevant and full regression suite and rule validation; check OpenSpec validate --strict; report failures/blockers.
