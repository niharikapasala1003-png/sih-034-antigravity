import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:legal_metrology_inspector/main.dart';
import 'package:legal_metrology_inspector/models/field_detail.dart';
import 'package:legal_metrology_inspector/models/verification_result.dart';
import 'package:legal_metrology_inspector/models/violation.dart';
import 'package:legal_metrology_inspector/screens/result/result_screen.dart';
import 'package:legal_metrology_inspector/widgets/field_checklist.dart';
import 'package:legal_metrology_inspector/widgets/score_indicator.dart';
import 'package:legal_metrology_inspector/widgets/status_badge.dart';
import 'package:legal_metrology_inspector/widgets/violation_card.dart';

void main() {
  group('Widget Tests', () {
    testWidgets('App root renders HomeScreen with header and scan card', (WidgetTester tester) async {
      await tester.pumpWidget(const LegalMetrologyInspectorApp());
      await tester.pump();

      expect(find.text('Legal Metrology'), findsOneWidget);
      expect(find.text('Scan Commodity Label'), findsOneWidget);
      expect(find.text('Start Label Scan'), findsOneWidget);
    });

    testWidgets('StatusBadge renders COMPLIANT, NON_COMPLIANT, REVIEW_REQUIRED states', (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: Column(
              children: [
                StatusBadge(status: 'COMPLIANT'),
                StatusBadge(status: 'NON_COMPLIANT'),
                StatusBadge(status: 'REVIEW_REQUIRED'),
              ],
            ),
          ),
        ),
      );

      expect(find.text('COMPLIANT'), findsOneWidget);
      expect(find.text('NON-COMPLIANT'), findsOneWidget);
      expect(find.text('REVIEW REQUIRED'), findsOneWidget);
    });

    testWidgets('ScoreIndicator displays whole number score and calculation formula', (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: ScoreIndicator(score: 80, status: 'NON_COMPLIANT'),
          ),
        ),
      );

      expect(find.text('Compliance Score'), findsOneWidget);
      expect(find.text('80'), findsOneWidget);
      expect(find.text(' / 100'), findsOneWidget);
      expect(find.text('80%'), findsOneWidget);
    });

    testWidgets('FieldChecklist renders all 5 mandatory declarations', (WidgetTester tester) async {
      final fields = {
        'mrp': FieldDetail(value: '149.00', confidence: 0.96, status: 'PASS'),
        'net_quantity': FieldDetail(value: '500 g', confidence: 0.94, status: 'PASS'),
      };

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: FieldChecklist(
              fieldsDetected: fields,
              unreadableFields: const ['packing_date'],
              passedRules: const ['MRP_001', 'QTY_001'],
            ),
          ),
        ),
      );

      expect(find.text('MRP (Maximum Retail Price)'), findsOneWidget);
      expect(find.text('Net Quantity / Weight / Volume'), findsOneWidget);
      expect(find.text('Manufacturer / Packer Details'), findsOneWidget);
      expect(find.text('Date of Packing / Mfg (Month/Year)'), findsOneWidget);
      expect(find.text('Consumer Care Helpline / Email'), findsOneWidget);
      expect(find.text('Detected: "149.00"'), findsOneWidget);
    });

    testWidgets('ViolationCard renders rule ID, field, detected value, severity, and reason', (WidgetTester tester) async {
      final violation = Violation(
        ruleId: 'MRP_001',
        field: 'mrp',
        detectedValue: '',
        severity: 'HIGH',
        reason: 'MRP declaration is missing.',
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ViolationCard(violation: violation),
          ),
        ),
      );

      expect(find.text('MRP_001'), findsOneWidget);
      expect(find.text('MRP'), findsOneWidget);
      expect(find.text('HIGH SEVERITY'), findsOneWidget);
      expect(find.text('MRP declaration is missing.'), findsOneWidget);
    });

    testWidgets('ResultScreen renders COMPLIANT state fully', (WidgetTester tester) async {
      final result = VerificationResult(
        id: 'test-audit-1',
        status: 'COMPLIANT',
        score: 100,
        violations: [],
        passedRules: ['MRP_001', 'QTY_001', 'MFR_001', 'DATE_001', 'CARE_001'],
        unreadableFields: [],
        fieldsDetected: {
          'mrp': FieldDetail(value: '149.00', confidence: 0.96, status: 'PASS'),
        },
        createdAt: DateTime.now(),
        summary: 'All mandatory declarations verified.',
      );

      await tester.pumpWidget(
        MaterialApp(
          home: ResultScreen(result: result),
        ),
      );

      expect(find.text('Compliance Audit Result'), findsOneWidget);
      expect(find.text('COMPLIANT'), findsOneWidget);
      expect(find.text('100'), findsOneWidget);
      expect(find.text('Scan Another Commodity'), findsOneWidget);
    });
  });
}
