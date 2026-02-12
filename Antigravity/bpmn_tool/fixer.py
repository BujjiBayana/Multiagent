import uuid
import xml.etree.ElementTree as ET

class BPMNFixer:
    def __init__(self, checker):
        self.checker = checker
        self.root = checker.root
        self.ns = checker.ns

    def fix(self, issues):
        fixes_applied = 0
        for issue in issues:
            element = issue['element']
            message = issue['message']
            
            # Fix IDs
            if not element.get('id'):
                new_id = f"Elem_{uuid.uuid4().hex[:8]}"
                element.set('id', new_id)
                fixes_applied += 1
                
            # Fix Labels
            if "missing a name/label" in message:
                tag_name = element.tag.split('}')[-1]
                element.set('name', f"Unnamed {tag_name}")
                fixes_applied += 1
                
            # Fix Sequence Flow Refs (Remove invalid flows?)
            # If a flow points to nothing, it is invalid. Removing it is safe-ish but breaks graph.
            # Stubs are better.
            if "refers to non-existent" in message:
                # If we remove the flow, we might orphan elements.
                # For now, let's just log this as "cannot fix automatically" or remove it.
                # Removing invalid XML references is usually better than keeping them.
                # To remove, we need the parent. ElementTree doesn't support getparent easily without building a map.
                # Let's try to find parent.
                parent = self._find_parent(self.root, element)
                if parent:
                    parent.remove(element)
                    fixes_applied += 1

            # Fix Start Event (Incoming flows)
            if "Start Event" in message and "should not have incoming" in message:
                 # Remove incoming flows to start event
                 incoming_refs = element.findall("bpmn:incoming", self.ns)
                 for inc in incoming_refs:
                     # We also need to remove the sequenceFlow that points here?
                     # That's harder. The "incoming" tag just holds a textual ID ref.
                     # We need to find the sequenceFlow with id=inc.text and remove it.
                     flow_id = inc.text
                     flow = self._find_element_by_id(flow_id)
                     if flow:
                         p = self._find_parent(self.root, flow)
                         if p:
                             p.remove(flow)
                     element.remove(inc)
                     fixes_applied += 1

            # Fix End Event (Outgoing flows)
            if "End Event" in message and "should not have outgoing" in message:
                 outgoing_refs = element.findall("bpmn:outgoing", self.ns)
                 for out in outgoing_refs:
                     flow_id = out.text
                     flow = self._find_element_by_id(flow_id)
                     if flow:
                         p = self._find_parent(self.root, flow)
                         if p:
                            p.remove(flow)
                     element.remove(out)
                     fixes_applied += 1

            # Fix Disconnected Activity (No incoming AND No outgoing)
            if "no incoming flow" in message or "no outgoing flow" in message:
                incoming = element.findall("bpmn:incoming", self.ns)
                outgoing = element.findall("bpmn:outgoing", self.ns)
                
                if len(incoming) == 0 and len(outgoing) == 0:
                     # Truly orphan. Remove it.
                     parent = self._find_parent(self.root, element)
                     if parent:
                         try:
                             parent.remove(element)
                             fixes_applied += 1
                             # Skip further processing for this element (it's gone)
                             continue 
                         except ValueError:
                             pass # Already removed
                
                # Partial Disconnect: Has incoming but no outgoing -> Connect to End Event
                elif len(outgoing) == 0:
                     # Create End Event
                     end_id = f"AutoEnd_{uuid.uuid4().hex[:8]}"
                     end_event = ET.Element(f"{{{self.ns['bpmn']}}}endEvent", id=end_id, name="Auto Fixed End")
                     
                     # Add incoming to End Event
                     end_inc = ET.SubElement(end_event, f"{{{self.ns['bpmn']}}}incoming")
                     
                     # Create Sequence Flow
                     flow_id = f"Flow_{uuid.uuid4().hex[:8]}"
                     flow = ET.Element(f"{{{self.ns['bpmn']}}}sequenceFlow", id=flow_id, sourceRef=element.get('id'), targetRef=end_id)
                     
                     # Add outgoing to current element
                     elem_out = ET.SubElement(element, f"{{{self.ns['bpmn']}}}outgoing")
                     elem_out.text = flow_id
                     end_inc.text = flow_id
                     
                     # Append to Process (Parent)
                     parent = self._find_parent(self.root, element)
                     if parent:
                         parent.append(end_event)
                         parent.append(flow)
                         fixes_applied += 1

                # Partial Disconnect: Has outgoing but no incoming -> Connect from Start Event
                elif len(incoming) == 0:
                     # Create Start Event
                     start_id = f"AutoStart_{uuid.uuid4().hex[:8]}"
                     start_event = ET.Element(f"{{{self.ns['bpmn']}}}startEvent", id=start_id, name="Auto Fixed Start")
                     
                     # Add outgoing to Start Event
                     start_out = ET.SubElement(start_event, f"{{{self.ns['bpmn']}}}outgoing")
                     
                     # Create Sequence Flow
                     flow_id = f"Flow_{uuid.uuid4().hex[:8]}"
                     flow = ET.Element(f"{{{self.ns['bpmn']}}}sequenceFlow", id=flow_id, sourceRef=start_id, targetRef=element.get('id'))
                     
                     # Add incoming to current element
                     elem_inc = ET.SubElement(element, f"{{{self.ns['bpmn']}}}incoming")
                     elem_inc.text = flow_id
                     start_out.text = flow_id
                     
                     # Append to Process (Parent)
                     parent = self._find_parent(self.root, element)
                     if parent:
                         # Insert start event at beginning? Or just append. order doesn't strictly matter for XML validity but nice for reading.
                         parent.insert(0, start_event)
                         parent.append(flow)
                         fixes_applied += 1

        return fixes_applied

    def _find_parent(self, root, target):
        for parent in root.iter():
            for child in parent:
                if child == target:
                    return parent
        return None

    def _find_element_by_id(self, eid):
        # This is slow but works
        for el in self.root.iter():
            if el.get('id') == eid:
                return el
        return None

    def save(self, filepath):
        self.checker.tree.write(filepath, encoding='utf-8', xml_declaration=True)
