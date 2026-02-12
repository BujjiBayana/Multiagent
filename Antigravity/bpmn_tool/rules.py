import xml.etree.ElementTree as ET

class BPMNRule:
    def __init__(self, rule_id, description, check_func, fix_func=None):
        self.rule_id = rule_id
        self.description = description
        self.check_func = check_func
        self.fix_func = fix_func

class BPMNRules:
    def __init__(self):
        self.rules = []
        self._register_rules()

    def _register_rules(self):
        self.rules.append(BPMNRule("R001", "Start Event must have no incoming flow and at least one outgoing flow", self.check_start_event))
        self.rules.append(BPMNRule("R002", "End Event must have at least one incoming flow and no outgoing flow", self.check_end_event))
        self.rules.append(BPMNRule("R003", "Activities must have at least one incoming and one outgoing flow", self.check_activity))
        self.rules.append(BPMNRule("R004", "All flow elements (except SequenceFlow) must have a name or label", self.check_labels))
        self.rules.append(BPMNRule("R005", "Sequence flows must have valid source and target references", self.check_sequence_refs))
        self.rules.append(BPMNRule("R006", "Gateways must have at least one incoming and one outgoing flow", self.check_gateway))
        # Add more rules as needed

    def check_start_event(self, root, ns):
        issues = []
        for event in root.findall(".//bpmn:startEvent", ns):
            incoming = event.findall("bpmn:incoming", ns)
            outgoing = event.findall("bpmn:outgoing", ns)
            if len(incoming) > 0:
                issues.append({"element": event, "message": f"Start Event '{event.get('id')}' should not have incoming flows."})
            if len(outgoing) == 0:
                issues.append({"element": event, "message": f"Start Event '{event.get('id')}' must have at least one outgoing flow."})
        return issues

    def check_end_event(self, root, ns):
        issues = []
        for event in root.findall(".//bpmn:endEvent", ns):
            incoming = event.findall("bpmn:incoming", ns)
            outgoing = event.findall("bpmn:outgoing", ns)
            if len(incoming) == 0:
                issues.append({"element": event, "message": f"End Event '{event.get('id')}' must have at least one incoming flow."})
            if len(outgoing) > 0:
                issues.append({"element": event, "message": f"End Event '{event.get('id')}' should not have outgoing flows."})
        return issues

    def check_activity(self, root, ns):
        issues = []
        # Checks task, userTask, serviceTask, etc.
        # This is a simplified check for generic tasks.
        tasks = root.findall(".//bpmn:task", ns) + \
                root.findall(".//bpmn:userTask", ns) + \
                root.findall(".//bpmn:serviceTask", ns) + \
                root.findall(".//bpmn:scriptTask", ns) + \
                root.findall(".//bpmn:manualTask", ns)

        for task in tasks:
            incoming = task.findall("bpmn:incoming", ns)
            outgoing = task.findall("bpmn:outgoing", ns)
            if len(incoming) == 0:
                issues.append({"element": task, "message": f"Task '{task.get('id')}' has no incoming flow."})
            if len(outgoing) == 0:
                issues.append({"element": task, "message": f"Task '{task.get('id')}' has no outgoing flow."})
        return issues

    def check_labels(self, root, ns):
        issues = []
        # Check specific elements that should be named
        elements_to_check = root.findall(".//bpmn:startEvent", ns) + \
                            root.findall(".//bpmn:endEvent", ns) + \
                            root.findall(".//bpmn:task", ns) + \
                            root.findall(".//bpmn:userTask", ns) + \
                            root.findall(".//bpmn:exclusiveGateway", ns) + \
                            root.findall(".//bpmn:parallelGateway", ns)
        
        for el in elements_to_check:
            name = el.get("name")
            if not name or name.strip() == "":
                 issues.append({"element": el, "message": f"Element '{el.get('id')}' ({el.tag.split('}')[-1]}) is missing a name/label."})
        return issues

    def check_sequence_refs(self, root, ns):
        issues = []
        all_ids = set()
        for el in root.iter():
            eid = el.get("id")
            if eid:
                all_ids.add(eid)

        for flow in root.findall(".//bpmn:sequenceFlow", ns):
            source = flow.get("sourceRef")
            target = flow.get("targetRef")
            if source not in all_ids:
                 issues.append({"element": flow, "message": f"Sequence flow '{flow.get('id')}' refers to non-existent source '{source}'."})
            if target not in all_ids:
                 issues.append({"element": flow, "message": f"Sequence flow '{flow.get('id')}' refers to non-existent target '{target}'."})
        return issues

    def check_gateway(self, root, ns):
        issues = []
        gateways = root.findall(".//bpmn:exclusiveGateway", ns) + \
                   root.findall(".//bpmn:parallelGateway", ns) + \
                   root.findall(".//bpmn:inclusiveGateway", ns)
        
        for gw in gateways:
            incoming = gw.findall("bpmn:incoming", ns)
            outgoing = gw.findall("bpmn:outgoing", ns)
            
            # Simplified check: gateways generally join or split, so need connections on both sides effectively
            # A strict check might allow join-only or split-only depending on context,
            # but usually a gateway sits `between` flows.
            if len(incoming) == 0:
                 issues.append({"element": gw, "message": f"Gateway '{gw.get('id')}' has no incoming flow."})
            if len(outgoing) == 0:
                 issues.append({"element": gw, "message": f"Gateway '{gw.get('id')}' has no outgoing flow."})
        return issues
