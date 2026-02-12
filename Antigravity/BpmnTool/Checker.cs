using System;
using System.Collections.Generic;
using System.Xml.Linq;
using System.Linq;

namespace BpmnTool
{
    public class BpmnChecker
    {
        public XDocument Document { get; private set; }
        private BpmnRules _rules;

        public BpmnChecker(string filepath)
        {
            Document = XDocument.Load(filepath);
            _rules = new BpmnRules();
        }

        public (double Score, List<BpmnIssue> Issues) Check()
        {
            var allIssues = new List<BpmnIssue>();
            var root = Document.Root;

            if (root == null)
                return (0.0, new List<BpmnIssue> { new BpmnIssue(null, "Invalid XML: No root element") });

            foreach (var rule in _rules.Rules)
            {
                allIssues.AddRange(rule(root));
            }

            var totalElements = root.Descendants().Count();
            double score = 100.0;
            
            if (totalElements > 0)
            {
                double deduction = ((double)allIssues.Count / totalElements) * 100.0;
                score = Math.Max(0.0, 100.0 - deduction);
            }

            return (score, allIssues);
        }

        public string GetReport(double score, List<BpmnIssue> issues)
        {
            var report = $"BPMN Adherence Score: {score:F2}%\n";
            report += $"Found {issues.Count} issues:\n";
            foreach (var issue in issues)
            {
                var id = issue.Element?.Attribute("id")?.Value ?? "Unknown ID";
                report += $"- [{id}] {issue.Message}\n";
            }
            return report;
        }
    }
}
