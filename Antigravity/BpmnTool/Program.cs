using System;
using System.IO;

namespace BpmnTool
{
    class Program
    {
        static void Main(string[] args)
        {
            if (args.Length < 4)
            {
                Console.WriteLine("Usage: dotnet run -- --input <input_file> --output <output_file>");
                return;
            }

            string inputPath = "";
            string outputPath = "";

            for (int i = 0; i < args.Length; i++)
            {
                if (args[i] == "--input" && i + 1 < args.Length) inputPath = args[i + 1];
                if (args[i] == "--output" && i + 1 < args.Length) outputPath = args[i + 1];
            }

            if (string.IsNullOrEmpty(inputPath) || string.IsNullOrEmpty(outputPath))
            {
                Console.WriteLine("Error: Please provide both input and output paths.");
                return;
            }

            if (!File.Exists(inputPath))
            {
                Console.WriteLine($"Error: Input file '{inputPath}' does not exist.");
                return;
            }

            Console.WriteLine($"Processing {inputPath}...");
            var checker = new BpmnChecker(inputPath);
            var (score, issues) = checker.Check();
            Console.WriteLine(checker.GetReport(score, issues));

            if (score >= 95.0)
            {
                Console.WriteLine("BPMN file meets adherence standards.");
                checker.Document.Save(outputPath);
                return;
            }

            int iteration = 0;
            int maxIterations = 100;

            while (score < 100.0 && iteration < maxIterations)
            {
                Console.WriteLine($"\n--- Iteration {iteration + 1} ---");
                var fixer = new BpmnFixer(checker);
                int fixes = fixer.Fix(issues);
                Console.WriteLine($"Applied {fixes} fixes.");

                (score, issues) = checker.Check();
                Console.WriteLine(checker.GetReport(score, issues));
                
                iteration++;
            }

            if (score == 100.0)
            {
                Console.WriteLine("\nSuccess! BPMN adherence met.");
            }
            else
            {
                Console.WriteLine("\nWarning: Could not reach 95% adherence after maximum iterations.");
            }

            Console.WriteLine($"Saving corrected file to {outputPath}");
            checker.Document.Save(outputPath);
        }
    }
}
