---
type: slide
---

# My Awesome Presentation

### A Demo of HackMD to PowerPoint

- Author: Your Name
- Date: 2026

----

## Agenda

- Introduction to the topic
- Key concepts with **bold** emphasis
- Code examples with _syntax highlighting_
- Q&A session

note:
Welcome everyone! This presentation will demonstrate all the features of the converter.

---

# Part 1: Introduction

----

## What is This Tool?

A Python-based converter that transforms HackMD/Marp markdown into professional PowerPoint presentations.

**Key Features:**
- Full Markdown support
- Syntax highlighting
- Slide master compatibility

----

## Inline Formatting Demo

- This is **bold text** for emphasis
- This is _italic text_ for subtle emphasis
- This is `inline code` for technical terms
- Visit [our website](https://example.com) for more info
- Task list: [ ] Todo item and [x] Completed item

---

# Part 2: Code Examples

----

## Python Code

```python
def greet(name: str) -> str:
    """Return a greeting message."""
    return f"Hello, {name}!"

# Usage
message = greet("World")
print(message)  # Output: Hello, World!
```

----

## Diff Example

```diff
  def process_data(data):
-     result = data.upper()
+     result = data.strip().upper()
+     if not result:
+         raise ValueError("Empty data")
      return result
```

----

## Separators Inside Code

Markup samples survive conversion — the `---` below is code, not a slide separator:

```yaml
service: api
---
replicas: 3
```

This whole slide stays one slide.

---

# Conclusion

Thank you for your attention!

- Questions?
- Feedback welcome
