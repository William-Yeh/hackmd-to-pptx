---
title: Preservation Fixture
type: slide
---

<style>
.reveal .slides h1 { color: #0891B2; }
code { font-family: Consolas; }
</style>

# 產品架構回顧

### 2024 Q1 Review

----

## Why now?

- 三個限制
- Adoption rose 42% between 2024-01-01 and 2024-03-01
- Contact [the team](https://example.com/team) or see https://example.com/report
- Acme Corp migrated Widget Pro with `git rebase -i`

note:
開場先講清楚為什麼是現在

----

## Config sample

```yaml
service: api
---
replicas: 3
timeout: 30
```

- The fence above contains `---` and must not split this slide

----

## Regional numbers

| Region | Users | Revenue |
|--------|-------|---------|
| APAC   | 1,200 | 99 USD  |
| EMEA   | 3,400 | 250 USD |

----

## Checklist

- [x] Ship 2024-03-01
- [ ] Review p99 latency
- Quoting the report: 「你帶走的是三個限制」

```python
client.fetch(timeout=30)
```

note:
這裡把數字帶過去就好，不用逐條念
