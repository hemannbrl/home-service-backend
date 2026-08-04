from apps.ai_assistance.retrieval import rank_findings_by_question


class _F:
    def __init__(self, title):
        self.title = title
        self.recommended_action = ""


def test_small_list_returns_all_unranked():
    findings = [_F("a"), _F("b"), _F("c")]
    assert rank_findings_by_question(findings, "roof leak", k=8) == findings


def test_large_list_is_ranked_to_top_k():
    findings = [_F(f"finding number {i}") for i in range(20)]
    ranked = rank_findings_by_question(findings, "attic moisture", k=5)
    assert len(ranked) == 5
    assert all(f in findings for f in ranked)


def test_empty_question_skips_ranking():
    findings = [_F(f"f{i}") for i in range(20)]
    assert rank_findings_by_question(findings, "   ", k=5) == findings
