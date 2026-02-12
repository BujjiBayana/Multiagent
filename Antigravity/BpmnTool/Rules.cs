using System;
using System.Collections.Generic;
using System.Linq;
using System.Xml.Linq;

namespace BpmnTool
{
    public record BpmnIssue(XElement Element, string Message);

    public class BpmnRules
    {
        private static XNamespace bpmn = "http://www.omg.org/spec/BPMN/20100524/MODEL";

        public List<Func<XElement, List<BpmnIssue>>> Rules { get; private set; }

        public BpmnRules()
        {
            Rules = new List<Func<XElement, List<BpmnIssue>>>
            {
                CheckStartEvent,
                CheckEndEvent,
                CheckActivities,
                CheckLabels,
                CheckSequenceFlowRefs,
                CheckGateways
            };
        }

        private List<BpmnIssue> CheckStartEvent(XElement root)
        {
            var issues = new List<BpmnIssue>();
            foreach (var startEvent in root.Descendants(bpmn + "startEvent"))
            {
                var incoming = startEvent.Elements(bpmn + "incoming").ToList();
                var outgoing = startEvent.Elements(bpmn + "outgoing").ToList();

                if (incoming.Any())
                    issues.Add(new BpmnIssue(startEvent, $"Start Event '{startEvent.Attribute("id")?.Value}' should not have incoming flows."));
                
                if (!outgoing.Any())
                    issues.Add(new BpmnIssue(startEvent, $"Start Event '{startEvent.Attribute("id")?.Value}' must have at least one outgoing flow."));
            }
            return issues;
        }

        private List<BpmnIssue> CheckEndEvent(XElement root)
        {
            var issues = new List<BpmnIssue>();
            foreach (var endEvent in root.Descendants(bpmn + "endEvent"))
            {
                var incoming = endEvent.Elements(bpmn + "incoming").ToList();
                var outgoing = endEvent.Elements(bpmn + "outgoing").ToList();

                if (!incoming.Any())
                    issues.Add(new BpmnIssue(endEvent, $"End Event '{endEvent.Attribute("id")?.Value}' must have at least one incoming flow."));
                
                if (outgoing.Any())
                    issues.Add(new BpmnIssue(endEvent, $"End Event '{endEvent.Attribute("id")?.Value}' should not have outgoing flows."));
            }
            return issues;
        }

        private List<BpmnIssue> CheckActivities(XElement root)
        {
            var issues = new List<BpmnIssue>();
            var activityTypes = new[] { "task", "userTask", "serviceTask", "scriptTask", "manualTask", "sendTask", "receiveTask" };
            
            foreach (var type in activityTypes)
            {
                foreach (var activity in root.Descendants(bpmn + type))
                {
                    var incoming = activity.Elements(bpmn + "incoming").ToList();
                    var outgoing = activity.Elements(bpmn + "outgoing").ToList();

                    if (!incoming.Any())
                        issues.Add(new BpmnIssue(activity, $"Activity '{activity.Attribute("id")?.Value}' has no incoming flow."));
                    
                    if (!outgoing.Any())
                        issues.Add(new BpmnIssue(activity, $"Activity '{activity.Attribute("id")?.Value}' has no outgoing flow."));
                }
            }
            return issues;
        }

        private List<BpmnIssue> CheckLabels(XElement root)
        {
            var issues = new List<BpmnIssue>();
            var checkTypes = new[] { "startEvent", "endEvent", "task", "userTask", "exclusiveGateway", "parallelGateway" };

            foreach (var type in checkTypes)
            {
                foreach (var el in root.Descendants(bpmn + type))
                {
                    var name = el.Attribute("name")?.Value;
                    if (string.IsNullOrWhiteSpace(name))
                    {
                        issues.Add(new BpmnIssue(el, $"Element '{el.Attribute("id")?.Value}' ({el.Name.LocalName}) is missing a name/label."));
                    }
                }
            }
            return issues;
        }

        private List<BpmnIssue> CheckSequenceFlowRefs(XElement root)
        {
            var issues = new List<BpmnIssue>();
            var allIds = root.Descendants().Select(e => e.Attribute("id")?.Value).Where(id => id != null).ToHashSet();

            foreach (var flow in root.Descendants(bpmn + "sequenceFlow"))
            {
                var source = flow.Attribute("sourceRef")?.Value;
                var target = flow.Attribute("targetRef")?.Value;

                if (source == null || !allIds.Contains(source))
                    issues.Add(new BpmnIssue(flow, $"Sequence flow '{flow.Attribute("id")?.Value}' refers to non-existent source '{source}'."));
                
                if (target == null || !allIds.Contains(target))
                    issues.Add(new BpmnIssue(flow, $"Sequence flow '{flow.Attribute("id")?.Value}' refers to non-existent target '{target}'."));
            }
            return issues;
        }
        
        private List<BpmnIssue> CheckGateways(XElement root)
        {
            var issues = new List<BpmnIssue>();
            var gwTypes = new[] { "exclusiveGateway", "parallelGateway", "inclusiveGateway" };
            
            foreach (var type in gwTypes)
            {
                foreach (var gw in root.Descendants(bpmn + type))
                {
                    var incoming = gw.Elements(bpmn + "incoming").ToList();
                    var outgoing = gw.Elements(bpmn + "outgoing").ToList();

                    if (!incoming.Any())
                         issues.Add(new BpmnIssue(gw, $"Gateway '{gw.Attribute("id")?.Value}' has no incoming flow."));
                    if (!outgoing.Any())
                         issues.Add(new BpmnIssue(gw, $"Gateway '{gw.Attribute("id")?.Value}' has no outgoing flow."));
                }
            }
            return issues;
        }
    }
}
