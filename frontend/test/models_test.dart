import 'package:flutter_test/flutter_test.dart';
import 'package:legal_metrology_inspector/models/field_detail.dart';
import 'package:legal_metrology_inspector/models/history_item.dart';
import 'package:legal_metrology_inspector/models/verification_result.dart';
import 'package:legal_metrology_inspector/models/violation.dart';

void main() {
  group('Model Serialization & Status Tests', () {
    test('Parse COMPLIANT verification response JSON', () {
      final json = {
        'id': 'test-uuid-101',
        'status': 'COMPLIANT',
        'score': 100,
        'violations': [],
        'passed_rules': ['MRP_001', 'QTY_001', 'MFR_001', 'DATE_001', 'CARE_001'],
        'unreadable_fields': [],
        'fields_detected': {
          'mrp': {'value': '149.00', 'confidence': 0.96, 'status': 'PASS'},
          'net_quantity': {'value': '500 g', 'confidence': 0.94, 'status': 'PASS'},
        },
        'created_at': '2026-08-31T10:00:00Z',
        'summary': 'All mandatory declarations verified.',
      };

      final result = VerificationResult.fromJson(json);
      expect(result.id, 'test-uuid-101');
      expect(result.isCompliant, true);
      expect(result.isNonCompliant, false);
      expect(result.isReviewRequired, false);
      expect(result.score, 100);
      expect(result.violations.isEmpty, true);
      expect(result.passedRules.length, 5);
      expect(result.fieldsDetected['mrp']?.value, '149.00');
      expect(result.fieldsDetected['mrp']?.confidence, 0.96);
    });

    test('Parse NON_COMPLIANT verification response JSON with violations', () {
      final json = {
        'id': 'test-uuid-102',
        'status': 'NON_COMPLIANT',
        'score': 80,
        'violations': [
          {
            'rule_id': 'MRP_001',
            'field': 'mrp',
            'detected_value': '',
            'severity': 'HIGH',
            'reason': 'MRP declaration is missing.',
          }
        ],
        'passed_rules': ['QTY_001', 'MFR_001', 'DATE_001', 'CARE_001'],
        'unreadable_fields': [],
        'fields_detected': {
          'net_quantity': {'value': '500 g', 'confidence': 0.94, 'status': 'PASS'},
        },
        'created_at': '2026-08-31T10:00:00Z',
        'summary': 'Non-compliance detected.',
      };

      final result = VerificationResult.fromJson(json);
      expect(result.isNonCompliant, true);
      expect(result.score, 80);
      expect(result.violations.length, 1);
      expect(result.violations.first.ruleId, 'MRP_001');
      expect(result.violations.first.severity, 'HIGH');
      expect(result.violations.first.field, 'mrp');
    });

    test('Parse REVIEW_REQUIRED verification response JSON with unreadable fields', () {
      final json = {
        'id': 'test-uuid-103',
        'status': 'REVIEW_REQUIRED',
        'score': 100,
        'violations': [],
        'passed_rules': ['QTY_001', 'MFR_001', 'DATE_001', 'CARE_001'],
        'unreadable_fields': ['mrp'],
        'fields_detected': {
          'mrp': {'value': '1?9', 'confidence': 0.35, 'status': 'UNREADABLE'},
        },
        'created_at': '2026-08-31T10:00:00Z',
        'summary': 'Some declarations could not be confidently read.',
      };

      final result = VerificationResult.fromJson(json);
      expect(result.isReviewRequired, true);
      expect(result.unreadableFields, ['mrp']);
      expect(result.violations.isEmpty, true);
    });

    test('Parse HistoryResponse JSON', () {
      final json = {
        'total': 2,
        'items': [
          {
            'id': 'v1',
            'created_at': '2026-08-31T10:00:00Z',
            'filename': 'label1.jpg',
            'status': 'COMPLIANT',
            'score': 100,
            'violations_count': 0,
            'unreadable_count': 0,
          },
          {
            'id': 'v2',
            'created_at': '2026-08-31T11:00:00Z',
            'filename': 'label2.jpg',
            'status': 'NON_COMPLIANT',
            'score': 80,
            'violations_count': 1,
            'unreadable_count': 0,
          }
        ]
      };

      final history = HistoryResponse.fromJson(json);
      expect(history.total, 2);
      expect(history.items.length, 2);
      expect(history.items.first.status, 'COMPLIANT');
      expect(history.items.last.status, 'NON_COMPLIANT');
    });
  });
}
