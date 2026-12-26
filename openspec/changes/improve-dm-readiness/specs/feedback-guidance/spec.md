## ADDED Requirements

### Requirement: Keep reporting private
The toolkit SHALL document logical splitting by UTF-8 byte count, separate stable report IDs and explicit authorization. Keep optional status lookup outside gameplay and disabled pending separate privacy review.

#### Scenario: feedback-guidance-1
- **WHEN** A sanitized report crosses the byte cap
- **THEN** Split into independently understandable reports without secrets or raw saves. Test multibyte input, exact cap and identical retry against a stub only.

#### Scenario: feedback-guidance-2
- **WHEN** Someone requests status
- **THEN** Keep current admin boundary. Any separately approved design must require an unpredictable receipt capability, limit abuse, avoid enumeration and expose only status with no listing, report body or player menu.
