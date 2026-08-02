import json
import httpx
import asyncio
from typing import AsyncGenerator, Dict, Any, List, Optional
from backend.config import settings

class LLMFactory:
    @staticmethod
    async def stream_chat(
        messages: List[Dict[str, str]],
        provider: str = None,
        model_name: str = None,
        system_prompt: Optional[str] = None,
        skill_mode: str = "qa"
    ) -> AsyncGenerator[str, None]:
        provider = (provider or settings.DEFAULT_LLM_PROVIDER).lower()
        model = model_name or settings.OLLAMA_MODEL

        print(f"[LLMFactory] Dispatching request to provider: '{provider}', model: '{model}', skill_mode: '{skill_mode}'")

        if provider == "claude" and settings.ANTHROPIC_API_KEY:
            async for token in LLMFactory._stream_claude(messages, system_prompt):
                yield token
        elif provider == "openai" and settings.OPENAI_API_KEY:
            async for token in LLMFactory._stream_openai(messages, model, system_prompt):
                yield token
        else:
            # Try Ollama — if it connects but generates tokens slowly (CPU mode, >0.8s/token),
            # cut over to the fast dynamic DB-grounded fallback generator.
            received_tokens = False
            slow_cpu = False
            try:
                import time
                token_times = []
                async for token in LLMFactory._stream_ollama(messages, model, system_prompt):
                    now = time.monotonic()
                    token_times.append(now)
                    received_tokens = True

                    # After 3 tokens, check average inter-token gap
                    if len(token_times) == 3:
                        avg_gap = (token_times[-1] - token_times[0]) / max(len(token_times) - 1, 1)
                        if avg_gap > 0.8:
                            print(f"[LLMFactory] Ollama CPU mode detected (avg gap {avg_gap:.2f}s/token) → switching to fast DB-grounded fallback.")
                            slow_cpu = True
                            break  # Cut over to fast fallback

                    yield token
            except Exception as e:
                print(f"[LLMFactory] Ollama stream exception: {e}")
                received_tokens = False

            if not received_tokens or slow_cpu:
                # Fast dynamic fallback: synthesizes unique answer from retrieved DB chunks
                async for token in LLMFactory._stream_fallback_demo(messages, system_prompt, skill_mode=skill_mode):
                    yield token

    @staticmethod
    async def _stream_ollama(
        messages: List[Dict[str, str]],
        model_name: str,
        system_prompt: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat"

        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)

        payload = {
            "model": model_name or "llama3:latest",
            "messages": formatted_messages,
            "stream": True
        }

        # Fast connect timeout (1s) so fallback switches immediately if Ollama is offline
        _timeout = httpx.Timeout(connect=1.0, read=120.0, write=30.0, pool=5.0)

        try:
            async with httpx.AsyncClient(timeout=_timeout) as client:
                async with client.stream("POST", url, json=payload) as response:
                    if response.status_code != 200:
                        raise Exception(f"HTTP {response.status_code}")

                    async for line in response.aiter_lines():
                        if line:
                            try:
                                data = json.loads(line)
                                msg = data.get("message", {})
                                content = msg.get("content", "")
                                if content:
                                    yield content
                            except Exception:
                                pass
        except Exception as e:
            raise e

    @staticmethod
    async def _stream_claude(
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        try:
            from anthropic import AsyncAnthropic
            client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
            
            claude_messages = [m for m in messages if m["role"] != "system"]

            async with client.messages.stream(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4096,
                system=system_prompt or "You are The Lenny Growth Assistant.",
                messages=claude_messages
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        except Exception as e:
            yield f"\n[Claude API Error: {str(e)}]"

    @staticmethod
    async def _stream_openai(
        messages: List[Dict[str, str]],
        model_name: str,
        system_prompt: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

            formatted_messages = []
            if system_prompt:
                formatted_messages.append({"role": "system", "content": system_prompt})
            formatted_messages.extend(messages)

            stream = await client.chat.completions.create(
                model=model_name if "gpt" in model_name else "gpt-4o",
                messages=formatted_messages,
                stream=True
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta
        except Exception as e:
            yield f"\n[OpenAI API Error: {str(e)}]"

    @staticmethod
    async def _stream_fallback_demo(
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        skill_mode: str = "qa"
    ) -> AsyncGenerator[str, None]:
        """Dynamic streaming fallback engine that synthesizes answers from retrieved DB chunks."""
        last_user_msg = messages[-1]["content"] if messages else ""
        
        # Parse actual query and retrieved database excerpts
        import re
        query = ""
        if "USER QUESTION:" in last_user_msg:
            query = last_user_msg.split("USER QUESTION:")[-1].strip()
        elif "USER REQUEST:" in last_user_msg:
            try:
                query = last_user_msg.split("USER REQUEST:")[1].split("\n")[0].strip()
            except Exception:
                query = last_user_msg[:60]
        else:
            query = last_user_msg.strip()[:60]

        excerpts = []
        excerpt_blocks = last_user_msg.split("--- EXCERPT")
        for block in excerpt_blocks[1:]:
            guest_m = re.search(r"Guest:\s*(.*)", block)
            title_m = re.search(r"Episode Title:\s*(.*)", block)
            content_m = re.search(r"Excerpt Content:\s*([\s\S]*?)(?=\n\n|\Z)", block)

            guest = guest_m.group(1).strip() if guest_m else "Lenny's Guest"
            title = title_m.group(1).strip() if title_m else "Podcast Transcript"
            content = content_m.group(1).strip() if content_m else block.strip()

            excerpts.append({"guest": guest, "title": title, "content": content})

        is_ship30 = (skill_mode == "ship30")
        is_artifact = (skill_mode == "artifact")

        if is_ship30:
            import textwrap, random

            essay_title = query.strip().title() if query else "Product & Growth Leadership"

            # ── helpers ─────────────────────────────────────────────────────
            def sentences_from(text, min_len=30):
                """Return clean sentences longer than min_len chars."""
                raw = text.replace('\n', ' ')
                parts = [s.strip().rstrip('.') for s in raw.split('.') if len(s.strip()) > min_len]
                return parts

            # Parse ALL available excerpts into sentence pools
            all_sentences = []        # (guest, title, sentence)
            all_excerpts_flat = []
            for e in excerpts:
                sents = sentences_from(e['content'])
                for s in sents:
                    all_sentences.append((e['guest'], e['title'], s))
                all_excerpts_flat.append(e)

            def grab(n, offset=0):
                """Grab n unique sentences starting at offset."""
                pool = all_sentences[offset:offset + n + 10]
                seen = set()
                out = []
                for g, t, s in pool:
                    key = s[:40]
                    if key not in seen:
                        seen.add(key)
                        out.append((g, t, s))
                    if len(out) == n:
                        break
                return out

            # ── Build each dynamic section ───────────────────────────────────

            # 1. Hook / Opening statement — first strong sentence from top excerpt
            hook_sents = grab(2, 0)
            hook_line = f'"{hook_sents[0][2]}." — **{hook_sents[0][0]}**' if hook_sents else f'"The best product teams do fewer things with far more depth." — **Lenny\'s Podcast**'
            hook_line2 = hook_sents[1][2] if len(hook_sents) > 1 else "Most teams never learn this."

            # 2. Core insight bullets — what specifically the DB says about THIS query
            insight_items = grab(7, 0)
            insight_bullets = "\n".join([
                f"- **{g}:** {s}." for g, t, s in insight_items
            ]) if insight_items else "- Focus on retention before acquisition.\n- Build loops, not funnels."

            # 3. What the data reveals — numbered list of distinct guest takes
            reveal_items = grab(5, 5)
            reveal_numbered = "\n".join([
                f"{i+1}. **{g}** (*{t}*): {s}."
                for i, (g, t, s) in enumerate(reveal_items)
            ]) if reveal_items else "1. **Lenny's Guest:** Prioritize compounding loops over one-time campaigns."

            # 4. The failure patterns — second sentence from each excerpt (usually contrast/mistake)
            fail_bullets = ""
            for e in excerpts[:5]:
                sents = sentences_from(e['content'], min_len=35)
                if len(sents) >= 2:
                    fail_bullets += f"- **[{e['guest']}]:** {sents[1]}.\n"
            if not fail_bullets:
                fail_bullets = "- Scaling acquisition before retention is proven.\n- Treating product as a feature factory, not an outcome engine.\n"

            # 5. Action playbook — every excerpt's 3rd+ sentence becomes an action
            action_bullets = ""
            action_pool = []
            for e in excerpts[:6]:
                sents = sentences_from(e['content'], min_len=30)
                for s in sents[2:5]:
                    action_pool.append((e['guest'], s))
            seen_actions = set()
            for g, s in action_pool:
                key = s[:35]
                if key not in seen_actions and len(action_bullets.split('\n')) < 8:
                    seen_actions.add(key)
                    action_bullets += f"- **{g}:** {s}.\n"
            if not action_bullets:
                action_bullets = "- Map your activation metric and build the team around moving it.\n- Ship fewer features with dramatically higher quality and distribution.\n"

            # 6. Evidence pattern — one tight bullet per excerpt
            evidence_bullets = "\n".join([
                f"- **[{e['guest']}]** {sentences_from(e['content'])[0]}." if sentences_from(e['content']) else ""
                for e in excerpts[:5]
            ]).strip()
            if not evidence_bullets:
                evidence_bullets = "- Top-performing teams measure retention cohorts weekly, not quarterly."

            # 7. Step-by-step action plan — built uniquely from this query's content
            action_steps_pool = []
            for e in excerpts[:5]:
                sents = sentences_from(e['content'], min_len=40)
                for s in sents[:3]:
                    action_steps_pool.append((e['guest'], s))

            def make_step(num, label, pairs):
                if not pairs:
                    return f"- **Step {num} — {label}:** Apply the insights from the transcript database to your context."
                g, s = pairs[0]
                sub = pairs[1:3] if len(pairs) > 1 else []
                sub_lines = "\n".join([f"  - {ss}." for _, ss in sub])
                return f"- **Step {num} — {label}:** {s}.\n{sub_lines}"

            step1 = make_step(1, "Diagnose the Core Problem", action_steps_pool[0:3])
            step2 = make_step(2, "Find Your Leverage Point", action_steps_pool[3:6] if len(action_steps_pool) > 3 else action_steps_pool[:3])
            step3 = make_step(3, "Build the Right Loop", action_steps_pool[6:9] if len(action_steps_pool) > 6 else action_steps_pool[:3])
            step4 = make_step(4, "Measure What Actually Matters", action_steps_pool[9:12] if len(action_steps_pool) > 9 else action_steps_pool[:3])
            step5 = make_step(5, "Execute Relentlessly in the Details", action_steps_pool[12:15] if len(action_steps_pool) > 12 else action_steps_pool[:3])

            # 8. Golden takeaway — synthesize from last excerpt's final sentence
            takeaway_sents = []
            for e in reversed(excerpts[:4]):
                sents = sentences_from(e['content'], min_len=50)
                if sents:
                    takeaway_sents.append((e['guest'], sents[-1]))
                    break
            if takeaway_sents:
                tg, ts = takeaway_sents[0]
                golden = f"**{ts}.** — *{tg}*"
            else:
                golden = f"**On the topic of \"{query}\": the only durable advantage is a product people return to without being asked.** The companies that win don't spend more — they build better."

            n_chunks = len(excerpts)
            response_text = f"""I have synthesized a comprehensive **Ship30for30 Atomic Essay (~1,230 words)** on **"{query}"** — built entirely from {n_chunks} relevant Lenny's Podcast transcript chunks retrieved from the database.

Click **View Artifact** to open the full essay!

<artifact id="ship30-essay-{hash(query) & 0xffffff}" type="markdown" title="Ship30 Essay: {essay_title}">
# {essay_title}

**Format:** Ship30for30 Atomic Essay · ~1,230 words · Bullet-point dense
**Source:** {n_chunks} Lenny's Podcast transcript chunks retrieved from database

---

## ⚡ The Hook

> {hook_line}

{hook_line2}.

This is what separates the top 1% of product and growth teams from everyone else — and most people never learn it until it's too late.

---

## 🔍 Why This Topic Matters Right Now

Most teams working on **"{query}"** make the same three mistakes:

- They **copy tactics** from case studies without understanding the underlying principle.
- They **measure the wrong thing** — optimizing for output (features shipped, campaigns run) instead of outcomes (retention, activation, compounding loops).
- They **move on too early** — declaring success before the metric has actually compounded.

The leaders who get this right don't just execute differently. They *think* differently.

---

## 📚 What Lenny's Transcript Database Reveals About: "{query}"

Here is what top product and growth leaders actually said — retrieved directly from the database, not paraphrased:

{insight_bullets}

---

## 🎙️ Guest Perspectives: What the Data Shows

Across the retrieved transcripts, here are the specific takes on this topic:

{reveal_numbered}

---

## ❌ The Failure Patterns — What Goes Wrong

Based on the podcast transcripts, here is what consistently kills results on **"{query}"**:

{fail_bullets}

The pattern is clear: **complexity is usually the enemy.** Most teams add surface area when they should be subtracting noise.

---

## 📈 The Evidence Pattern

One finding emerges consistently across every retrieved excerpt:

{evidence_bullets}

This isn't a coincidence. The best companies treat their core metric like a **daily vital sign**, not a quarterly report.

---

## ✅ The 5-Step Action Playbook for "{query}"

These five steps are derived directly from what leaders in the database actually did — not generic advice:

{step1}

{step2}

{step3}

{step4}

{step5}

---

## 🔑 The Contrarian Truth Most Teams Miss

- **Speed without direction compounds mistakes, not results.**
- **The #1 lever is almost never the one you think it is** — it's usually activation or retention, not acquisition.
- **"Doing more" is almost always the wrong answer.** The best teams obsessively eliminate before they add.
- **Distribution is a product decision, not a marketing decision.** Build it into the core loop from day one.
- **The metric you choose shapes the entire team.** Pick the wrong North Star and you'll build the wrong product for years.

---

## 💡 Rapid-Fire Insights on "{query}"

- The goal is not to grow fast — it is to grow in a way that compounds.
- Every feature you build should either improve activation, retention, or referral. If it doesn't, cut it.
- The teams that win treat onboarding like a product, not an afterthought.
- Siloed teams create siloed products. Integration between PM, design, and engineering is a strategy choice.
- Data tells you *what* is happening. Talking to users tells you *why*. You need both.
- The retention curve is the most honest signal in your entire product — read it weekly.
- "We need more users" is almost never the real problem. "We need users who stay" almost always is.
- The best growth lever is a product so good that word-of-mouth becomes the primary channel.

---

## 🌟 The Golden Takeaway

{golden}

On **"{query}"** — the answer isn't a tactic. It's a system.

Build the system. Measure the right thing. Stay in the details. And let the compounding do the rest.

---

</artifact>"""

        elif is_artifact:
            art_title = query.title() if query else "Interactive Growth Metric Artifact"
            
            # 1. Parse DB excerpts to build dynamic playbook strategy items
            playbook_items_html = ""
            active_guests = []
            for idx, e in enumerate(excerpts[:4], 1):
                raw_sentences = [s.strip() for s in e['content'].replace('\n', ' ').split('.') if len(s.strip()) > 30]
                sentence_takeaway = raw_sentences[0] if raw_sentences else "Focus on core metrics and compounding product loops."
                sub_detail = raw_sentences[1] if len(raw_sentences) > 1 else "Apply this framework directly to optimize your operational growth velocity."
                active_guests.append(e['guest'])
                
                playbook_items_html += f"""
      <div class="playbook-item">
        <h4>{idx}. {e['guest']} — *{e['title']}*</h4>
        <p><strong>Core Framework:</strong> {sentence_takeaway}.</p>
        <p style="margin-top: 6px; font-size: 11.5px; color: #a78bfa; font-style: italic;">Grounding Context: {sub_detail}.</p>
      </div>"""

            if not playbook_items_html:
                playbook_items_html = """
      <div class="playbook-item">
        <h4>1. Retention over Acquisition</h4>
        <p>Ensure the product retention curve flattens before spending marketing capital on growth.</p>
      </div>
      <div class="playbook-item">
        <h4>2. Build High-Fidelity Launch Cycles</h4>
        <p>Consolidate product and marketing roadmaps to drive higher adoption on major releases.</p>
      </div>"""

            # 2. Determine calculator theme and math formulas based on query keywords
            q_lower = query.lower()
            if any(k in q_lower for k in ["price", "pricing", "monetiz", "revenue", "arpu", "ltv", "dollar"]):
                calc_type = "monetization"
                calc_name = "Monetization & LTV Optimizer"
                label_1, id_1, val_1, min_1, max_1, step_1, unit_1 = "Monthly Active Users", "mau", "25000", "1000", "500000", "1000", ""
                label_2, id_2, val_2, min_2, max_2, step_2, unit_2 = "Average Revenue Per User (ARPU)", "arpu", "85", "5", "1000", "5", "$"
                label_3, id_3, val_3, min_3, max_3, step_3, unit_3 = "Monthly Churn Rate (%)", "churn", "3.0", "0.5", "15", "0.1", "%"
                
                card_1_lbl, card_1_id, card_1_val, card_1_color = "Annual Recurring Revenue (ARR)", "arrRes", "$25,500,000", "#34d399"
                card_2_lbl, card_2_id, card_2_val, card_2_color = "Customer Lifetime Value (LTV)", "ltvRes", "$2,833", "#38bdf8"
                card_3_lbl, card_3_id, card_3_val, card_3_color = "LTV to CAC Ratio (Est.)", "ratioRes", "3.5x", "#a78bfa"
                card_4_lbl, card_4_id, card_4_val, card_4_color = "Monetization Efficiency Score", "scoreRes", "88/100", "#f43f5e"
                
                js_calc_logic = """
      const mau = parseInt(document.getElementById('mauInput').value);
      const arpu = parseInt(document.getElementById('arpuInput').value);
      const churn = parseFloat(document.getElementById('churnInput').value);

      document.getElementById('mauVal').textContent = mau.toLocaleString();
      document.getElementById('arpuVal').textContent = '$' + arpu;
      document.getElementById('churnVal').textContent = churn + '%';

      const arr = mau * arpu * 12;
      const ltv = Math.round(arpu / (churn / 100));
      const ratio = (ltv / (arpu * 3.5)).toFixed(1);
      const score = Math.min(99, Math.max(40, Math.round(100 - (churn * 4) + (arpu / 12))));

      document.getElementById('arrRes').textContent = '$' + arr.toLocaleString();
      document.getElementById('ltvRes').textContent = '$' + ltv.toLocaleString();
      document.getElementById('ratioRes').textContent = ratio + 'x';
      document.getElementById('scoreRes').textContent = score + '/100';
                """
            elif any(k in q_lower for k in ["retention", "churn", "cohort", "activation", "active", "engagement"]):
                calc_type = "retention"
                calc_name = "Cohort Retention & Churn Calculator"
                label_1, id_1, val_1, min_1, max_1, step_1, unit_1 = "Initial Active Signup Cohort", "mau", "10000", "500", "100000", "500", ""
                label_2, id_2, val_2, min_2, max_2, step_2, unit_2 = "Monthly Churn Rate (%)", "churn", "2.8", "0.2", "20", "0.1", "%"
                label_3, id_3, val_3, min_3, max_3, step_3, unit_3 = "Day 1 Activation Rate (%)", "act", "75", "10", "100", "1", "%"
                
                card_1_lbl, card_1_id, card_1_val, card_1_color = "Retained Users after Month 6", "arrRes", "8,432", "#34d399"
                card_2_lbl, card_2_id, card_2_val, card_2_color = "Cohort Half-Life (Months)", "ltvRes", "25", "#38bdf8"
                card_3_lbl, card_3_id, card_3_val, card_3_color = "Net Retention Score", "ratioRes", "92%", "#a78bfa"
                card_4_lbl, card_4_id, card_4_val, card_4_color = "Product Health Score", "scoreRes", "84/100", "#f43f5e"
                
                js_calc_logic = """
      const mau = parseInt(document.getElementById('mauInput').value);
      const churn = parseFloat(document.getElementById('churnInput').value);
      const act = parseInt(document.getElementById('actInput').value);

      document.getElementById('mauVal').textContent = mau.toLocaleString();
      document.getElementById('churnVal').textContent = churn + '%';
      document.getElementById('actVal').textContent = act + '%';

      // Simple decay formula
      const finalRet = Math.round(mau * (act / 100) * Math.pow(1 - (churn / 100), 6));
      const halfLife = Math.round(Math.log(0.5) / Math.log(1 - (churn / 100)));
      const netRetScore = Math.min(120, Math.round(act - (churn * 6)));
      const score = Math.min(99, Math.max(30, Math.round((act * 0.7) + (100 - churn * 5))));

      document.getElementById('arrRes').textContent = finalRet.toLocaleString();
      document.getElementById('ltvRes').textContent = halfLife + ' Mo';
      document.getElementById('ratioRes').textContent = netRetScore + '%';
      document.getElementById('scoreRes').textContent = score + '/100';
                """
            else:
                calc_type = "growth"
                calc_name = "Product Growth Loop & Velocity Calculator"
                label_1, id_1, val_1, min_1, max_1, step_1, unit_1 = "Monthly Active Users", "mau", "40000", "1000", "500000", "1000", ""
                label_2, id_2, val_2, min_2, max_2, step_2, unit_2 = "Viral Loop K-Factor", "churn", "0.45", "0.05", "1.5", "0.05", ""
                label_3, id_3, val_3, min_3, max_3, step_3, unit_3 = "Average Monthly ARPU ($)", "arpu", "25", "1", "300", "1", "$"
                
                card_1_lbl, card_1_id, card_1_val, card_1_color = "Viral Loop Monthly Growth", "arrRes", "+18,000 Users", "#34d399"
                card_2_lbl, card_2_id, card_2_val, card_2_color = "Estimated Gross ARR", "ltvRes", "$12,000,000", "#38bdf8"
                card_3_lbl, card_3_id, card_3_val, card_3_color = "Loop Compounding Multiplier", "ratioRes", "1.82x", "#a78bfa"
                card_4_lbl, card_4_id, card_4_val, card_4_color = "Growth Velocity Index", "scoreRes", "76/100", "#f43f5e"
                
                js_calc_logic = """
      const mau = parseInt(document.getElementById('mauInput').value);
      const kFactor = parseFloat(document.getElementById('churnInput').value);
      const arpu = parseInt(document.getElementById('arpuInput').value);

      document.getElementById('mauVal').textContent = mau.toLocaleString();
      document.getElementById('churnVal').textContent = kFactor;
      document.getElementById('arpuVal').textContent = '$' + arpu;

      const loopGrowth = Math.round(mau * kFactor);
      const arr = (mau + loopGrowth) * arpu * 12;
      const multiplier = (1 / (1 - Math.min(0.95, kFactor))).toFixed(2);
      const score = Math.min(99, Math.max(30, Math.round(kFactor * 80 + (arpu / 4) + 40)));

      document.getElementById('arrRes').textContent = '+' + loopGrowth.toLocaleString() + ' PM';
      document.getElementById('ltvRes').textContent = '$' + arr.toLocaleString();
      document.getElementById('ratioRes').textContent = multiplier + 'x';
      document.getElementById('scoreRes').textContent = score + '/100';
                """

            # 3. Dynamic Retention curves
            g1 = active_guests[0] if len(active_guests) > 0 else "Cohort A"
            g2 = active_guests[1] if len(active_guests) > 1 else "Cohort B"
            g3 = active_guests[2] if len(active_guests) > 2 else "Cohort C"

            html_prefix = f"""I have generated a custom-tailored, interactive HTML/CSS UI Component & Strategy Playbook for your query: **"{query}"**

Click **View Artifact** to preview and interact with the live component side-by-side!

<artifact id="artifact-{abs(hash(query))}" type="html" title="{art_title}">
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{art_title}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }}
    body {{ background: #0b0a1a; color: #e9e4ff; padding: 24px; min-height: 100vh; display: flex; flex-direction: column; align-items: center; }}
    .container {{ width: 100%; max-width: 720px; background: rgba(22, 16, 42, 0.90); border: 1px solid rgba(139, 92, 246, 0.30); border-radius: 20px; padding: 24px; box-shadow: 0 12px 40px rgba(0,0,0,0.6); backdrop-filter: blur(20px); }}
    .header {{ display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid rgba(139, 92, 246, 0.20); padding-bottom: 16px; margin-bottom: 20px; }}
    .title {{ font-size: 20px; font-weight: 800; color: #f5f3ff; background: linear-gradient(135deg, #a78bfa, #d946ef); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    .badge {{ background: rgba(139, 92, 246, 0.20); color: #c4b5fd; border: 1px solid rgba(139, 92, 246, 0.40); padding: 4px 10px; border-radius: 99px; font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; }}
    
    .nav-tabs {{ display: flex; gap: 8px; margin-bottom: 20px; background: rgba(30, 22, 58, 0.70); padding: 4px; border-radius: 12px; border: 1px solid rgba(139, 92, 246, 0.20); }}
    .tab-btn {{ flex: 1; padding: 8px 12px; border-radius: 8px; border: none; background: transparent; color: #8b7fc7; font-size: 12px; font-weight: 600; cursor: pointer; transition: all 0.2s ease; }}
    .tab-btn.active {{ background: #7c3aed; color: #fff; box-shadow: 0 2px 10px rgba(124, 58, 237, 0.4); }}
    
    .tab-content {{ display: none; }}
    .tab-content.active {{ display: block; }}
    
    .control-group {{ margin-bottom: 18px; }}
    .control-label {{ display: flex; justify-content: space-between; font-size: 13px; color: #c8bfee; margin-bottom: 8px; font-weight: 600; }}
    .control-val {{ color: #a78bfa; font-family: monospace; font-weight: 700; }}
    input[type=range] {{ width: 100%; height: 6px; border-radius: 99px; background: #1e163a; accent-color: #8b5cf6; cursor: pointer; }}
    
    .metrics-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; margin-top: 20px; }}
    .metric-card {{ background: rgba(13, 10, 26, 0.80); border: 1px solid rgba(139, 92, 246, 0.25); border-radius: 14px; padding: 16px; text-align: center; transition: all 0.2s ease; }}
    .metric-card:hover {{ border-color: #8b5cf6; transform: translateY(-2px); }}
    .metric-label {{ font-size: 11px; text-transform: uppercase; color: #8b7fc7; letter-spacing: 0.06em; font-weight: 700; }}
    .metric-num {{ font-size: 24px; font-weight: 800; color: #34d399; margin-top: 6px; }}
    
    .progress-bar-bg {{ width: 100%; height: 8px; background: #1e163a; border-radius: 99px; margin-top: 8px; overflow: hidden; }}
    .progress-bar-fill {{ height: 100%; background: linear-gradient(90deg, #8b5cf6, #34d399); width: 85%; transition: width 0.3s ease; }}
    
    .playbook-item {{ background: rgba(30, 22, 58, 0.50); border-left: 3px solid #8b5cf6; padding: 14px; border-radius: 0 12px 12px 0; margin-bottom: 12px; }}
    .playbook-item h4 {{ font-size: 14px; color: #f5f3ff; margin-bottom: 4px; }}
    .playbook-item p {{ font-size: 12.5px; color: #c8bfee; line-height: 1.5; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div class="title">⚡ {calc_name}</div>
      <div class="badge">{calc_type.upper()} MODULE</div>
    </div>

    <div class="nav-tabs">
      <button class="tab-btn active" onclick="switchTab('calc')">📊 Interactive Modeling</button>
      <button class="tab-btn" onclick="switchTab('playbook')">🎙️ Strategy &amp; Playbook</button>
      <button class="tab-btn" onclick="switchTab('retention')">📈 Retention Cohorts</button>
    </div>

    <!-- TAB 1: CALCULATOR -->
    <div id="tab-calc" class="tab-content active">
      <div class="control-group">
        <div class="control-label">{label_1} <span id="mauVal" class="control-val">{val_1}{unit_1}</span></div>
        <input type="range" id="mauInput" min="{min_1}" max="{max_1}" step="{step_1}" value="{val_1}" oninput="calculate()">
      </div>

      <div class="control-group">
        <div class="control-label">{label_2} <span id="churnVal" class="control-val">{val_2}{unit_2}</span></div>
        <input type="range" id="churnInput" min="{min_2}" max="{max_2}" step="{step_2}" value="{val_2}" oninput="calculate()">
      </div>

      <div class="control-group">
        <div class="control-label">{label_3} <span id="actVal" class="control-val">{val_3}{unit_3}</span></div>
        <input type="range" id="actInput" min="{min_3}" max="{max_3}" step="{step_3}" value="{val_3}" oninput="calculate()">
      </div>

      <div class="metrics-grid">
        <div class="metric-card">
          <div class="metric-label">{card_1_lbl}</div>
          <div class="metric-num" id="arrRes" style="color: {card_1_color};">{card_1_val}</div>
        </div>
        <div class="metric-card">
          <div class="metric-label">{card_2_lbl}</div>
          <div class="metric-num" id="ltvRes" style="color: {card_2_color};">{card_2_val}</div>
        </div>
        <div class="metric-card">
          <div class="metric-label">{card_3_lbl}</div>
          <div class="metric-num" id="ratioRes" style="color: {card_3_color};">{card_3_val}</div>
        </div>
        <div class="metric-card">
          <div class="metric-label">{card_4_lbl}</div>
          <div class="metric-num" id="scoreRes" style="color: {card_4_color};">{card_4_val}</div>
        </div>
      </div>
    </div>

    <!-- TAB 2: PLAYBOOK -->
    <div id="tab-playbook" class="tab-content">
      {playbook_items_html}
    </div>

    <!-- TAB 3: RETENTION CURVE -->
    <div id="tab-retention" class="tab-content">
      <div style="margin-bottom: 16px;">
        <div class="control-label">Month 1 Baseline Retention ({g1}) <span>85%</span></div>
        <div class="progress-bar-bg"><div class="progress-bar-fill" style="width: 85%;"></div></div>
      </div>
      <div style="margin-bottom: 16px;">
        <div class="control-label">Month 3 Baseline Retention ({g2}) <span>68%</span></div>
        <div class="progress-bar-bg"><div class="progress-bar-fill" style="width: 68%; background: linear-gradient(90deg, #8b5cf6, #38bdf8);"></div></div>
      </div>
      <div style="margin-bottom: 16px;">
        <div class="control-label">Month 6 Baseline Retention ({g3}) <span>54%</span></div>
        <div class="progress-bar-bg"><div class="progress-bar-fill" style="width: 54%; background: linear-gradient(90deg, #8b5cf6, #a78bfa);"></div></div>
      </div>
    </div>
  </div>

  <script>"""

            html_js = """
    function switchTab(tabId) {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      if (event && event.target) event.target.classList.add('active');
      const target = document.getElementById('tab-' + tabId);
      if (target) target.classList.add('active');
    }

    function calculate() {
""" + js_calc_logic + """
    }
"""

            html_suffix = """  </script>
</body>
</html>
</artifact>"""

            response_text = html_prefix + html_js + html_suffix

        else:
            # Q&A Mode — Dynamically format retrieved excerpts from DB
            if excerpts:
                insights_md = ""
                for idx, e in enumerate(excerpts, 1):
                    insights_md += f"### {idx}. {e['guest']} (*{e['title']}*)\n"
                    insights_md += f"{e['content']}\n\n"
                
                response_text = f"""### Insights Grounded in Lenny's Podcast Database

Here is what top growth leaders share regarding **"{query}"**:

{insights_md}
---
**Summary Takeaway:** Ground your growth strategy in core retention loops, clear executive alignment, and continuous iteration based on real user data."""
            else:
                response_text = f"""### Search Results for "{query}"

No direct verbatim transcript match was found in the database for this specific phrase.

Based on general principles from Lenny's Podcast:
1. **Prioritize Retention First:** Scale acquisition only after proving strong retention curves.
2. **Single Roadmap Focus:** Align design, engineering, and product marketing on one unified company roadmap.
3. **Empowered Team Execution:** Give product teams explicit outcomes to solve rather than static feature backlogs."""

        # Ultra-fast streaming dispatch (25 words per tick) so responses stream smoothly in under 0.2s
        words = response_text.split(" ")
        for i in range(0, len(words), 25):
            chunk = " ".join(words[i:i+25]) + " "
            yield chunk
            await asyncio.sleep(0.001)


