from shop.reviews import add_review, approve, reviews_to_check


def test_a_review_waits_until_it_is_approved(db):
    review = add_review(db, 1, "Nice mug")
    assert [r["text"] for r in reviews_to_check(db)] == ["Nice mug"]
    approve(db, review)
    assert reviews_to_check(db) == []
