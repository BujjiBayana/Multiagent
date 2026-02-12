using System;
using System.Collections.Generic;
using System.Xml.Linq;
using System.Linq;

namespace BpmnTool
{
    public class BpmnFixer
    {
        private BpmnChecker _checker;
        private XNamespace bpmn = "http://www.omg.org/spec/BPMN/20100524/MODEL";

        public BpmnFixer(BpmnChecker checker)
        {
            _checker = checker;
        }

        public int Fix(List<BpmnIssue> issues)
        {
            int fixesApplied = 0;
            var document = _checker.Document;
            var root = document.Root;

            foreach (var issue in issues)
            {
                var element = issue.Element;
                var message = issue.Message;

                if (element == null) continue;

                // Fix IDs
                if (element.Attribute("id") == null)
                {
                    element.SetAttributeValue("id", $"Elem_{Guid.NewGuid().ToString("N").Substring(0, 8)}");
                    fixesApplied++;
                }

                // Fix Labels
                if (message.Contains("missing a name/label"))
                {
                    var name = element.Name.LocalName;
                    element.SetAttributeValue("name", $"Unnamed {name}");
                    fixesApplied++;
                }

                // Fix Start Event Incoming
                if (message.Contains("Start Event") && message.Contains("should not have incoming"))
                {
                    var incoming = element.Elements(bpmn + "incoming").ToList();
                    foreach (var inc in incoming)
                    {
                        var flowId = inc.Value;
                        // Find and remove the sequence flow
                        var flow = root.Descendants(bpmn + "sequenceFlow").FirstOrDefault(sf => sf.Attribute("id")?.Value == flowId);
                        flow?.Remove();
                        inc.Remove();
                        fixesApplied++;
                    }
                }

                // Fix End Event Outgoing
                if (message.Contains("End Event") && message.Contains("should not have outgoing"))
                {
                    var outgoing = element.Elements(bpmn + "outgoing").ToList();
                    foreach (var outg in outgoing)
                    {
                        var flowId = outg.Value;
                        var flow = root.Descendants(bpmn + "sequenceFlow").FirstOrDefault(sf => sf.Attribute("id")?.Value == flowId);
                        flow?.Remove();
                        outg.Remove();
                        fixesApplied++;
                    }
                }
                
                // Fix Invalid Refs (orphaned sequence flows)
                if (message.Contains("refers to non-existent"))
                {
                    // If a flow refers to a non-existent node, we should probably remove the flow
                    // to prevent graph corruption.
                    if (element.Name.LocalName == "sequenceFlow")
                    {
                        // Also remove the references in source/target nodes if possible?
                        // That's complex because we don't know who points to this flow easily without building a graph.
                        // But mostly incoming/outgoing tags hold the flow ID.
                        // For now just removing the flow definition itself clears the "sequence flow" error,
                        // but might leave dangling "incoming/outgoing" tags in other nodes.
                        // The next validation pass might catch "Activity has no incoming flow" etc.
                        
                        // Let's try to clean up references to this flow
                        var flowId = element.Attribute("id")?.Value;
                        if (flowId != null)
                        {
                            var refs = root.Descendants().Where(e => (e.Name.LocalName == "incoming" || e.Name.LocalName == "outgoing") && e.Value == flowId).ToList();
                            foreach (var r in refs) r.Remove();
                        }
                        
                        // Ensure valid before removing
                        if (element.Parent != null)
                        {
                            element.Remove();
                            fixesApplied++;
                        }
                    }
                }

                // Fix Disconnected Activity (No incoming AND No outgoing)
                if (message.Contains("has no incoming flow") || message.Contains("has no outgoing flow"))
                {
                    // If it has NEITHER, it's an orphan node.
                    var incoming = element.Elements(bpmn + "incoming").ToList();
                    var outgoing = element.Elements(bpmn + "outgoing").ToList();
                    
                    if (!incoming.Any() && !outgoing.Any())
                    {
                         // Truly orphan. Remove it?
                         if (element.Parent != null)
                         {
                             element.Remove();
                             fixesApplied++;
                         }
                    }
                    }
            }

            return fixesApplied;
        }

        public void Save(string outputDetails)
        {
            _checker.Document.Save(outputDetails);
        }
    }
}
