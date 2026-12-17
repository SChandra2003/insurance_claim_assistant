import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from unittest.mock import Mock
from knowledgehub.schemas.review import ReviewCreateRequest, ReviewDecisionRequest
from streamlit.testing.v1 import AppTest

from knowledgehub.api import review_store
from knowledgehub.api.routes import reviews


class DashboardTests(TestCase):
    def test_admin_queue(self):
        def get(url, **kwargs):
            data = reviews.list_reviews() if url.endswith("/pending") else {
                "claims": [{"claim_id": "A", "estimated_damage_amount": 12000}]
            }
            return Mock(json=lambda: data)

        def post(url, json, **kwargs):
            result = reviews.decide_review(ReviewDecisionRequest(**json))
            return Mock(json=result.model_dump)

        with TemporaryDirectory() as folder, patch.object(review_store, "DB_PATH", Path(folder) / "test.db"), \
                patch("requests.get", get), patch("requests.post", post):
            for claim in "ABC":
                item = reviews.create_review(ReviewCreateRequest(claim_id=claim, summary=claim))
            reviews.decide_review(ReviewDecisionRequest(review_id=item.review_id, decision="approved",
                                                        reviewed_by="other", approved_amount="400"))
            ui = AppTest.from_file(str(Path(__file__).parents[2] / "streamlit_app.py"))
            ui.session_state.auth_user = {"role": "admin", "username": "admin"}
            ui.run()
            self.assertEqual(re.findall(r"<dd[^>]*>([^<]+)</dd>", ui.get("html")[0].proto.body), ["3", "0", "0", "₹0.00"])
            self.assertEqual(ui.number_input[0].value, 12000)
            ui.number_input[0].set_value(9500.50).run()
            next(b for b in ui.button if "Approve Reimbursement" in b.label).click().run()
            next(b for b in ui.button if "Reject Reimbursement" in b.label).click().run()
            self.assertFalse(ui.error)
            self.assertEqual(re.findall(r"<dd[^>]*>([^<]+)</dd>", ui.get("html")[0].proto.body), ["3", "1", "1", "₹9,500.50"])
            self.assertEqual(len(ui.expander), 3)
