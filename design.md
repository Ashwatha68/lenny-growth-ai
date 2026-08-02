# UI/UX Design System Specification
## The Lenny Growth Assistant

---

## 1. Aesthetic Philosophy & Visual Identity

The design system for **The Lenny Growth Assistant** is crafted following **Impeccable.style** standards—delivering a stunning, premium, state-of-the-art workspace aesthetic.

Key Design Principles:
1. **Glassmorphism & Depth:** Translucent dark obsidian backdrops, ultra-subtle border glows (`1px solid rgba(255,255,255,0.08)`), and multi-layered backdrop blurs.
2. **Tailored Color Palette:** Deep violet background, radiant neon cyan/indigo active states, emerald source badges, and warm amber artifact highlights.
3. **Immersive Side-by-Side Split Workspace:** Interactive Claude-like split pane where chat stream and Artifact Drawer co-exist harmoniously without layout shifts.
4. **Micro-Animations & Feedback:** Soft hover state lifts, glowing input borders on focus, active LLM model pulse indicators, and smooth SSE token streaming transitions.

---

## 2. Design Tokens & Color Palette

```css
:root {
  /* Surface Colors */
  --bg-dark: #090B10;
  --bg-card: rgba(18, 22, 34, 0.75);
  --bg-sidebar: rgba(12, 15, 23, 0.90);
  --bg-drawer: #0F131F;
  --bg-input: rgba(25, 31, 48, 0.6);

  /* Accent Colors */
  --accent-primary: #6366F1;   /* Electric Indigo */
  --accent-secondary: #06B6D4; /* Radiant Cyan */
  --accent-amber: #F59E0B;     /* Warm Amber for Ship30 skill */
  --accent-emerald: #10B981;   /* Emerald Green for Citations */
  --accent-pink: #EC4899;      /* Hot Pink highlights */

  /* Glassmorphism & Borders */
  --border-glass: rgba(255, 255, 255, 0.08);
  --border-glow: rgba(99, 102, 241, 0.4);
  --glass-blur: blur(16px);

  /* Typography */
  --font-family: 'Inter', system-ui, -apple-system, sans-serif;
  --font-mono: 'JetBrains Mono', Fira Code, monospace;
}
```

---

## 3. UI Component Anatomy

```
+-----------------------------------------------------------------------------------------------+
| TOP BAR: [Logo: Lenny Growth AI]   [Skill: Podcast Q&A | Ship30 Essay]   [Model Toggle: Ollama|Claude] |
+-----------------------------------------------------------------------------------------------+
|               |                                              |                                |
| SIDEBAR       | CHAT STREAM WORKSPACE                        | ARTIFACT DRAWER (Claude-Style) |
|               |                                              |                                |
| [+ New Chat]  | Assistant Bubble:                            | [Tabs: Preview | Code | Raw]   |
|               | "According to Brian Chesky..."               | +----------------------------+ |
| Chat 1        |                                              | | <iframe sandbox="..."      | |
| Chat 2        | +------------------------------------------+ | |   srcDoc="<html>...</html>"| |
| Chat 3        | | Citation Card: Brian Chesky (Airbnb) [^1]| | |                            | |
|               | +------------------------------------------+ | |                            | |
| Index Status: |                                              | |                            | |
| [303 Episodes]| +------------------------------------------+ | +----------------------------+ |
| Indexed 100%  | | Artifact Badge: [HTML: Growth Calculator]| | [Copy Code]  [Full Screen] |
|               | +------------------------------------------+ |                                |
|               |                                              |                                |
|               | INPUT BOX:                                   |                                |
|               | [ Ask a PM question or generate essay... ]   |                                |
+-----------------------------------------------------------------------------------------------+
```

---

## 4. Key Interactive Components

### 4.1 Model Engine Toggle Switch
- **Visual Design:** Dynamic capsule toggle switch.
- **States:**
  - **Local (Ollama):** Neon Emerald pulse indicator with active local model name tag (e.g. `llama3:latest`).
  - **Cloud (Claude/OpenAI):** Electric Indigo glow with key validation state.

### 4.2 Citation Cards
- Accordion cards attached to assistant responses.
- Displays guest avatar/icon, episode title, publish date, and snippet summary.

### 4.3 Side-by-Side Artifact Drawer
- Opens seamlessly when the user clicks an artifact badge.
- Includes resizable splitter handle.
- Features three tabs:
  1. **Live Preview:** Interactive iframe for HTML/CSS components.
  2. **Formatted View:** Markdown document rendering.
  3. **Code Editor View:** Syntax-highlighted raw snippet with one-click copy.
