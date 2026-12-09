"""Phase 5 orchestration: blueprint + research -> validated study notes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from studymate.ai.service import AIService
from studymate.analysis.models import TopicAnalysis
from studymate.config.settings import AISettings, load_ai_settings
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.notes.assembly import assemble_notes
from studymate.notes.content_policy import derive_content_policy
from studymate.notes.digest import build_digest
from studymate.notes.errors import NotesInputError
from studymate.notes.generation import NotesGenerator
from studymate.notes.models import GenerationMeta, StudyNotes
from studymate.notes.outline import build_outline
from studymate.notes.validation import validate_notes
from studymate.research.models import ResearchResult

ProgressCallback = Callable[[int, int, str], None]


class NotesService:
    """Generates, assembles, and validates study notes for one blueprint."""

    def __init__(
        self,
        ai_service: AIService | None = None,
        settings: AISettings | None = None,
        clock: Callable[[], datetime] | None = None,
        progress: ProgressCallback | None = None,
    ) -> None:
        self.settings = settings or load_ai_settings()
        self.ai_service = ai_service or AIService(settings=self.settings)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._progress = progress

    def _report(self, step: int, total: int, label: str) -> None:
        if self._progress is not None:
            self._progress(step, total, label)

    @staticmethod
    def validate_inputs(blueprint: object, research: object) -> None:
        """Raise a safe error unless both Phase 3 and Phase 4 inputs are usable."""
        if not isinstance(blueprint, TopicAnalysis) or not blueprint.is_in_scope:
            raise NotesInputError("An in-scope topic analysis is required.")
        if not isinstance(research, ResearchResult):
            raise NotesInputError("A validated research result is required.")
        if research.subject != blueprint.subject or research.topic != blueprint.original_topic:
            raise NotesInputError("The research does not belong to this topic analysis.")
        if not research.validation.passed:
            raise NotesInputError("The research result did not pass validation.")
        if not research.sources or not research.findings:
            raise NotesInputError(
                "The research has no usable evidence yet. Run research again or choose a clearer topic."
            )

    def run(self, blueprint: TopicAnalysis, research: ResearchResult) -> StudyNotes:
        self.validate_inputs(blueprint, research)

        subject = get_subject_by_name(blueprint.subject, load_subjects())
        if subject is None:
            raise NotesInputError("The selected subject is not supported.")

        outline = build_outline(blueprint, max_sections=self.settings.notes_max_sections)
        digests = build_digest(blueprint, research, outline)
        policy = derive_content_policy(blueprint)
        generator = NotesGenerator(self.ai_service, self.settings)

        total_steps = len(outline.sections) + 1
        section_payloads: list[tuple[object, dict]] = []
        for index, planned in enumerate(outline.sections, start=1):
            self._report(index - 1, total_steps, f"Writing section {index} of {len(outline.sections)}...")
            payload = generator.generate_section(
                blueprint, subject, planned, digests[planned.section_id], policy
            )
            section_payloads.append((planned, payload))

        self._report(total_steps - 1, total_steps, "Preparing FAQs and viva questions...")
        research_context = (
            "\n".join(f"- {finding.statement}" for finding in research.findings[:8])
            or "No findings were available."
        )
        synthesis = generator.generate_synthesis(blueprint, subject, research_context)

        self._report(total_steps, total_steps, "Validating study notes...")
        generation = GenerationMeta(
            provider=getattr(self.ai_service, "provider_name", "unknown"),
            model=getattr(self.ai_service, "model_name", "unknown"),
            ai_requests=generator.ai_requests,
            corrective_attempts=generator.corrective_attempts,
            sections_generated=len(section_payloads),
            sections_failed=0,
        )

        notes = assemble_notes(
            blueprint=blueprint,
            research=research,
            outline=outline,
            section_payloads=section_payloads,
            synthesis=synthesis,
            generated_at=self._clock().isoformat(timespec="seconds"),
            generation=generation,
        )
        summary = validate_notes(notes, blueprint, research)
        from dataclasses import replace

        return replace(notes, validation=summary)
