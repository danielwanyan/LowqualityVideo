import asyncio
import json
from pathlib import Path
import unittest

from code_nodes import boundary_attention_builder

ROOT = Path(__file__).resolve().parents[1]


class Args:
    def __init__(self, params):
        self.params = params


class GenericRuleBoundaryTransportTest(unittest.TestCase):
    def test_positive_and_negative_policy_cases_reach_the_real_consumer(self):
        rules = (ROOT / 'rules/lowquality_video_rules_structured_v1.json').read_text()
        cases = json.loads((ROOT / 'tests/fixtures/v74_generic_rule_cases.json').read_text())['cases']
        for case in cases:
            with self.subTest(case=case['name'], expected=case['expected_rule_result']):
                self.assertIs(case['synthetic'], True)
                result = asyncio.run(boundary_attention_builder.main(Args({
                    'rules_json_body': rules,
                    'video_text_panel': json.dumps({'asr_text': case['asr'], 'ocr_text': case['ocr'],
                        'signals': {'has_hard_sell_terms': case['has_hard_sell_terms']}}),
                    'video_data_quality_json': json.dumps({'video_frames_available': True,
                        'asr_available': bool(case['asr']), 'ocr_available': bool(case['ocr'])}),
                    'product_aux_panel': 'COUNTRY: JP\nPRODUCT_IMAGE_COUNT: 1',
                    'product_aux_data_quality_json': json.dumps({'product_images_available': True,
                        'country_available': True}),
                })))
                self.assertIn(case['issue_type'], result['active_boundary_groups'].split(', '))
                for check in case['contract_checks']:
                    self.assertTrue(check['phrase'] in result[check['field']],
                        f"Missing {check['field']} policy for {case['name']}: {check['phrase']}")
                # The consuming packet carries evidence and rules, never fixture verdicts or case names.
                self.assertNotIn(case['name'], result['boundary_attention_packet'])
                self.assertNotIn('expected_rule_result', result['boundary_attention_packet'])

    def test_piracy_positive_paths_cannot_use_layout_or_demographic_proof(self):
        rules = json.loads((ROOT / 'rules/lowquality_video_rules_structured_v1.json').read_text())
        rule = next(r for r in rules['rules'] if r['id'] == 'V3')
        paths = ' '.join(rule['triggers'] + rule['required_evidence'])
        self.assertTrue('independently verified China-local context' in paths)
        self.assertTrue('actual source reuse or recording proof' in paths)
        for obsolete in ('strict sandwich or real China-local', 'faceless supplier-style hand path',
                         'same hand or forearm cue', 'face/hand cues are supporting'):
            self.assertNotIn(obsolete, paths)


if __name__ == '__main__':
    unittest.main()
