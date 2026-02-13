import logging
from typing import Optional

from langchain_core.documents import Document

logger = logging.getLogger(__name__)


def grade_documents_by_score(
    documents_with_scores: list[tuple[Document, float]],
    min_score: float = 0.0,
    relative_threshold: Optional[float] = 0.8,
    score_drop_threshold: Optional[float] = 0.15,
) -> list[tuple[Document, float]]:
    """
    Фильтрует документы по similarity score без использования LLM.

    Использует три критерия фильтрации:

    1. Абсолютный порог (min_score) - отсекает документы ниже порога
    2. Относительный порог (relative_threshold) - документы должны иметь score
       не меньше чем (лучший score * relative_threshold)
    3. Детекция падения score (score_drop_threshold) - если разница между
       соседними документами превышает порог, отсекаем остальные

    :param documents_with_scores: Документы с similarity scores
    :param min_score: Минимальный абсолютный score (0.0-1.0)
    :param relative_threshold: Мин. отношение score к лучшему (0.0-1.0, None — отключить)
    :param score_drop_threshold: Макс. допустимое падение score (0.0-1.0, None — отключить)
    :returns: Отфильтрованный список документов
    """
    if not documents_with_scores:
        return []

    sorted_docs = sorted(documents_with_scores, key=lambda x: x[1], reverse=True)

    best_score = sorted_docs[0][1]
    relevant = []

    for i, (doc, score) in enumerate(sorted_docs):
        if score < min_score:
            logger.debug(f"Doc {i}: score {score:.3f} < min_score {min_score}")
            break

        if relative_threshold is not None:
            min_relative = best_score * relative_threshold
            if score < min_relative:
                logger.debug(
                    f"Doc {i}: score {score:.3f} < relative threshold "
                    f"{min_relative:.3f} ({relative_threshold * 100:.0f}% of {best_score:.3f})"
                )
                break

        if score_drop_threshold is not None and i > 0:
            prev_score = sorted_docs[i - 1][1]
            drop = prev_score - score
            if drop > score_drop_threshold:
                logger.debug(f"Doc {i}: score drop {drop:.3f} > threshold {score_drop_threshold}")
                break

        relevant.append((doc, score))

    if relevant:
        scores = [s for _, s in relevant]
        logger.info(
            f"Score grading: {len(sorted_docs)} -> {len(relevant)} documents. "
            f"Scores: {max(scores):.3f} - {min(scores):.3f}"
        )
    else:
        logger.info(f"Score grading: {len(sorted_docs)} -> 0 documents")

    return relevant
