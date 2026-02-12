import argparse
import sys
import os

# Ensure we can import modules from current directory
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from rules import BPMNRules
    from checker import BPMNChecker
    from fixer import BPMNFixer
except ImportError:
    # Fallback for running as module
    from .rules import BPMNRules
    from .checker import BPMNChecker
    from .fixer import BPMNFixer

def main():
    parser = argparse.ArgumentParser(description="BPMN 2.0 Check and Correction Tool")
    parser.add_argument("--input", required=True, help="Path to input BPMN file")
    parser.add_argument("--output", required=True, help="Path to output corrected BPMN file")
    parser.add_argument("--max-iterations", type=int, default=100, help="Maximum number of correction iterations")
    
    args = parser.parse_args()
    
    input_path = args.input
    output_path = args.output
    
    print(f"Processing {input_path}...")
    
    # Initial Check
    checker = BPMNChecker(input_path)
    score, issues = checker.check()
    print(checker.get_report(score, issues))
    
    if score == 100.0:
        print("BPMN file meets adherence standards.")
        checker.tree.write(output_path)
        return

    # Fix Loop
    iteration = 0
    while score < 100.0 and iteration < args.max_iterations:
        print(f"\n--- Iteration {iteration + 1} ---")
        fixer = BPMNFixer(checker)
        fixes_applied = fixer.fix(issues)
        print(f"Applied {fixes_applied} fixes.")
        
        # Re-check
        # We need to re-run checker on the modified tree.
        # Check logic in checker uses self.root which is modified in-place by fixer (which uses checker.root).
        # So we just call check() again.
        score, issues = checker.check()
        print(checker.get_report(score, issues))
        
        iteration += 1

    if score == 100.0:
        print("\nSuccess! BPMN adherence met.")
    else:
        print("\nWarning: Could not reach 95% adherence after maximum iterations.")
        
    print(f"Saving corrected file to {output_path}")
    checker.tree.write(output_path)

if __name__ == "__main__":
    main()
