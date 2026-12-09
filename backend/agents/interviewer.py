"""Agent 6: Adaptive Interview Agent — conducts and evaluates repo-grounded interviews."""
from typing import Any, Dict, List
from backend.llm.model_router import get_model_router, LLMNotConfiguredError, LLMProviderError


class AdaptiveInterviewAgent:
    def generate_initial_questions(
        self,
        mode: str,
        repos: List[Dict[str, Any]],
        evidences: List[Dict[str, Any]],
        job_role: str,
    ) -> List[Dict[str, str]]:
        questions: List[Dict[str, str]] = []
        top_repo = repos[0]["name"] if repos else "your primary repository"
        top_files = sorted({ev["file_path"] for ev in evidences if ev.get("repo_name") == top_repo})[:2]
        file_ref = ", ".join(top_files) if top_files else "the main entry point"

        if mode == "project_defense":
            questions.append(
                {
                    "question": f"Walk through the architecture of '{top_repo}' (specifically {file_ref}) and explain one key design trade-off you made.",
                    "focus": "Architecture & Trade-offs",
                    "source_ref": top_repo,
                }
            )
        elif mode == "behavioral":
            questions.append(
                {
                    "question": f"Tell me about a difficult bug or requirement change you handled while building '{top_repo}' for a {job_role} context.",
                    "focus": "STAR Behavioral",
                    "source_ref": top_repo,
                }
            )
        else:
            skills = sorted({ev["skill_name"] for ev in evidences[:5]})
            skill_str = ", ".join(skills) if skills else "your core stack"
            questions.append(
                {
                    "question": f"In '{top_repo}', how did you structure error handling, data validation, and dependencies across {skill_str}?",
                    "focus": "Technical Depth",
                    "source_ref": top_repo,
                }
            )
        return questions

    async def evaluate_and_adapt(
        self,
        question: str,
        answer: str,
        repo_context: str,
    ) -> Dict[str, Any]:
        words = [w for w in answer.strip().split() if w]
        word_count = len(words)
        has_reasoning = any(k in answer.lower() for k in ("because", "trade-off", "tradeoff", "instead", "latency", "complexity", "test", "schema"))

        # Deterministic baseline evaluation
        clarity = min(100, max(20, word_count * 2))
        depth = 75 if has_reasoning and word_count >= 25 else (50 if word_count >= 15 else 25)
        correctness = round((clarity * 0.4 + depth * 0.6), 1)
        follow_up = (
            "Can you dive deeper into how you would test edge cases and handle failures in that component?"
            if depth < 70
            else "If traffic or data volume grew 10x, which bottleneck in that file would fail first and how would you redesign it?"
        )
        feedback = (
            "Good explanation with clear reasoning."
            if depth >= 70
            else "Try explaining why you chose that implementation over alternatives and reference specific modules or failure modes."
        )

        router = get_model_router()
        evaluation_mode = "deterministic_rubric"
        if router.is_available:
            try:
                prompt = (
                    f"Question: {question}\n"
                    f"Candidate Answer: {answer}\n"
                    f"Repository Context:\n{repo_context[:1500]}\n\n"
                    "Evaluate technical correctness, clarity, and depth (0-100), give concise feedback, "
                    "and ask 1 adaptive follow-up question."
                )
                res = await router.generate_text(prompt=prompt, temperature=0.2)
                if res.text:
                    feedback = res.text[:800]
                    evaluation_mode = f"llm:{res.provider}/{res.model}"
            except (LLMNotConfiguredError, LLMProviderError):
                pass

        return {
            "technical_correctness": correctness,
            "clarity_score": clarity,
            "depth_score": depth,
            "feedback": feedback,
            "follow_up_question": follow_up,
            "evaluation_mode": evaluation_mode,
        }
