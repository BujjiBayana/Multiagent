import xml.etree.ElementTree as ET
from bpmn_tool.rules import BPMNRules

class BPMNChecker:
    def __init__(self, filepath):
        self.filepath = filepath
        self.tree = ET.parse(filepath)
        self.root = self.tree.getroot()
        # BPMN namespace is often tricky, usually it's "http://www.omg.org/spec/BPMN/20100524/MODEL"
        # We need to handle namespaces properly.
        self.ns = {'bpmn': 'http://www.omg.org/spec/BPMN/20100524/MODEL'}
        
        # Register namespaces to make finding easier
        for prefix, uri in self.ns.items():
            ET.register_namespace(prefix, uri)

        self.rules_engine = BPMNRules()

    def check(self):
        all_issues = []
        total_checks = 0
        passed_checks = 0
        
        # We'll run each rule and collect issues
        for rule in self.rules_engine.rules:
            issues = rule.check_func(self.root, self.ns)
            if not issues:
                passed_checks += 1
            all_issues.extend(issues)
            total_checks += 1
            
        # simpler score: (passed / total_rules) * 100
        # OR better: 100 - (number of issues * penalty)
        # Let's go with a percentage of *elements* that are valid, or just rigid rule adherence.
        # User asked for "adherence percentage".
        # Let's count total elements and how many have issues?
        # Or just 100 - (issues * 5) clamped to 0?
        # Let's try: 100 - (len(all_issues) / total_elements * 100) if total_elements > 0 else 0
        
        total_elements = len(list(self.root.iter()))
        score = 100.0
        if total_elements > 0:
            deduction = (len(all_issues) / total_elements) * 100
            score = max(0.0, 100.0 - deduction)
        
        return score, all_issues

    def get_report(self, score, issues):
        report = f"BPMN Adherence Score: {score:.2f}%\n"
        report += f"Found {len(issues)} issues:\n"
        for issue in issues:
            elem_id = issue['element'].get('id', 'Unknown ID')
            report += f"- [{elem_id}] {issue['message']}\n"
        return report
