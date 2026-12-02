# Autopilot: onboard-to-pilot

Started in refine on 2026-12-02.

## D1 specify: Are these the right requirements and acceptance criteria?

- **Options**: yes / no
- **Chosen**: yes - agreed to REQ-HARNESS-014 and REQ-HARNESS-015 as modified (fallback peer `pilot`), and to the proposal's assumptions: refine keeps its "Compact first?" stop when pilot hands over; pilot loops on after `/specworks-done` (with `stop here`); the harness peer is renamed outright, no `onboard` alias
- **Why**: a yes/no that continues the flow; the assumptions are the recommended answers to the refinement's open questions
- **Hard**: yes - settles product intent (the three open questions of the refinement)
- **Undo**: edit proposal.md and the harness delta, then `/specworks-specify onboard-to-pilot`

## D2 design: Create this API as stubs?

- **Options**: yes / no
- **Chosen**: yes - skill folder `specworks-pilot`, `peers/pilot.py` `PilotPeer` (`@connector("pilot")`), `PEERS`/`__all__` name `PilotPeer`, `FALLBACK = "pilot"`
- **Why**: a yes/no that agrees to the API continues the flow
- **Hard**: yes - settles the API (renames that break callers of `OnboardPeer` and the `onboard` peer)
- **Undo**: back to design: edit design.md `## Interfaces`, then `/specworks-build onboard-to-pilot`

## Stop: validate passed
