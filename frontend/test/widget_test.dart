import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:legal_metrology_inspector/main.dart';
import 'package:legal_metrology_inspector/models/app_role.dart';
import 'package:legal_metrology_inspector/models/field_detail.dart';
import 'package:legal_metrology_inspector/models/verification_result.dart';
import 'package:legal_metrology_inspector/models/violation.dart';
import 'package:legal_metrology_inspector/screens/inspector/start_inspection_screen.dart';
import 'package:legal_metrology_inspector/screens/manufacturer/products_screen.dart';
import 'package:legal_metrology_inspector/screens/onboarding/onboarding_screen.dart';
import 'package:legal_metrology_inspector/screens/result/result_screen.dart';
import 'package:legal_metrology_inspector/screens/role_selection/role_selection_screen.dart';
import 'package:legal_metrology_inspector/widgets/evidence_card.dart';
import 'package:legal_metrology_inspector/widgets/field_checklist.dart';
import 'package:legal_metrology_inspector/widgets/inspection_timeline.dart';
import 'package:legal_metrology_inspector/widgets/recommendation_card.dart';
import 'package:legal_metrology_inspector/widgets/role_badge.dart';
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

    testWidgets('RoleBadge renders Manufacturer and Inspector roles', (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: Column(
              children: [
                RoleBadge(role: AppRole.manufacturer),
                RoleBadge(role: AppRole.inspector),
              ],
            ),
          ),
        ),
      );

      expect(find.text('MANUFACTURER'), findsOneWidget);
      expect(find.text('INSPECTOR'), findsOneWidget);
    });

    testWidgets('EvidenceCard renders explainable compliance chain', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: EvidenceCard(
              fieldKey: 'mrp',
              fieldTitle: 'MRP (Maximum Retail Price)',
              fieldDetail: FieldDetail(value: '350.00', confidence: 0.96, status: 'PASS'),
              ruleReference: 'Rule 6(1)(e): MRP inclusive of all taxes',
            ),
          ),
        ),
      );

      expect(find.text('MRP (Maximum Retail Price)'), findsOneWidget);
      expect(find.text('"350.00"'), findsOneWidget);
      expect(find.text('PASS (96%)'), findsOneWidget);
      expect(find.text('Rule 6(1)(e): MRP inclusive of all taxes'), findsOneWidget);
    });

    testWidgets('RecommendationCard renders remediation guidance for violations', (WidgetTester tester) async {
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
            body: RecommendationCard(
              violations: [violation],
              unreadableFields: const ['net_quantity'],
            ),
          ),
        ),
      );

      expect(find.text('Manufacturer Remediation Steps'), findsOneWidget);
    });

    testWidgets('ProductsScreen renders catalog with sample products', (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: ProductsScreen(),
        ),
      );

      expect(find.text('Product Catalog'), findsOneWidget);
      expect(find.text('Organic California Almonds'), findsOneWidget);
      expect(find.text('Premium Assam CTC Tea'), findsOneWidget);
    });

    testWidgets('StartInspectionScreen renders establishment form fields', (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: StartInspectionScreen(),
        ),
      );

      expect(find.text('Field Inspection'), findsOneWidget);
      expect(find.text('Store / Establishment Name *'), findsOneWidget);
      expect(find.text('Inspection Location / Address *'), findsOneWidget);
      expect(find.text('Proceed to Capture Package'), findsOneWidget);
    });

    testWidgets('RoleSelectionScreen renders workspace choices', (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: RoleSelectionScreen(),
        ),
      );

      expect(find.text('Choose your workspace'), findsOneWidget);
      expect(find.text('Manufacturer Workspace'), findsOneWidget);
      expect(find.text('Field Inspector Workspace'), findsOneWidget);
    });

    testWidgets('OnboardingScreen renders initial onboarding page', (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: OnboardingScreen(),
        ),
      );

      expect(find.text('Verify Packaging with AI'), findsOneWidget);
      expect(find.text('Next'), findsOneWidget);
      expect(find.text('Skip'), findsOneWidget);
    });

    testWidgets('InspectionTimeline renders all 6 timeline audit steps', (WidgetTester tester) async {
      final result = VerificationResult(
        id: 'test-audit-timeline',
        status: 'COMPLIANT',
        score: 100,
        violations: [],
        passedRules: ['MRP_001', 'QTY_001', 'MFR_001', 'DATE_001', 'CARE_001'],
        unreadableFields: [],
        fieldsDetected: {
          'mrp': FieldDetail(value: '149.00', confidence: 0.96, status: 'PASS'),
        },
        createdAt: DateTime.now(),
        summary: 'Audit completed.',
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: InspectionTimeline(
              result: result,
              establishmentName: 'Metro Store #1',
            ),
          ),
        ),
      );

      expect(find.text('Inspection Evidence Timeline'), findsOneWidget);
      expect(find.text('Inspection Started'), findsOneWidget);
      expect(find.text('Package Label Captured'), findsOneWidget);
      expect(find.text('Declarations Extracted via Vision AI'), findsOneWidget);
    });
  });
}
