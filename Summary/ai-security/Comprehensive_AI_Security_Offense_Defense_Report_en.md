# Comprehensive Report on Cutting-Edge AI Security Offense and Defense

## Main Content Overview

### I. Security Challenges in the AI Era and Industry Collaboration

#### Key Viewpoints

- AI‑era security challenges: new scenarios and businesses demand prevention of “black swan” events.
- Industry collaboration: AI security requires collective participation; challenges reveal new attack postures and methods.
- The importance of external perspective: leverage the broader ecosystem to raise the security baseline.

#### Key Initiatives

1. Global Challenge Events
   - 3,000+ participants.
   - Discovery of numerous unforeseen attack methods.
   - Confrontation drives defensive capability improvement.
2. Multi‑Dimensional Defense
   - Coverage for cloud customers and e‑commerce customers.
   - End‑to‑end defense from hardware bottom to application top.
   - Coordinated defense combining cloud and Security Operations Center (SOC).

### II. AI Market Development and Security Protection

#### Key Viewpoints

- China’s AI market grows rapidly: in 1H23, large‑model penetration reached 65.1% among the top 1,000 enterprises.
- Application mode evolution: from simple human‑computer interaction to intelligent‑agent development and complex applications.
- Security protection is urgent: risks grow exponentially as AI applications deepen.

#### Key Technological Innovations

1. Common AI Security Pitfalls
   - Data poisoning and model theft: injecting malicious data into training sets or stealing models.
   - Prompt injection and inference attacks: exfiltrate sensitive data or manipulate responses via inputs.
   - Privacy and bias: over‑reliance on AI causes data misuse and ethical issues.
   - Shadow AI and supply‑chain vulnerabilities: unauthorized tools introduce risks.
2. International Vendor Security Strategy Comparison
   - Microsoft: unbiased and fair AI; socially inclusive AI.
   - AWS (Amazon Web Services): Bedrock guardrails; model evaluation and selection; Amazon Comprehend.
   - Meta: Llama guard; responsible model deployment.
   - Google: AI security framework; SynthID content watermarking; ShieldGemma.
   - OpenAI: red‑team/blue‑team networks; model fine‑tuning; content watermarking.
   - Anthropic: API community security tools; security bug‑bounty programs.
   - Salesforce: trustworthy Einstein 1 platform; fact‑consistency flows.
   - IBM (International Business Machines): trustworthy AI toolkit; AI Guardrails.

### III. Three‑Layer AI Security Protection System

#### Key Viewpoints

- Three layers: infrastructure, large models, and applications.
- A comprehensive defense system across the full lifecycle from design to deployment.
- Productized security capabilities forming systematic protection via a matrix.

#### Key Technological Innovations

1. Layered AI‑Era Security Risks
   Infrastructure‑Layer Risks:
   - 83% MCP (Model Context Protocol) deployments have vulnerabilities.
   - 100+ backdoored open‑source models.
   - 150k Ollama component security risks.
   - 43% MCP servers with unauthorized access.
   - $1B compute infrastructure under threat.

   Large‑Model Security Risks:
   - Prompt attacks; malicious code generation.
   - Manufacturing contraband; black‑gray attacks.
   - Model jailbreak.
   - Tool pollution and call hijacking.

   AI Application Risks:
   - AI face forgery; AI application attacks.
   - AI application Distributed Denial of Service (DDoS).
   - Cross‑Site Scripting (XSS), data leaks, etc., re‑manifesting in AI scenarios.

2. Challenges to Large‑Model Security
   - GPT‑5 breached within hours of release.
   - GitHub MCP prompt‑injection vulnerabilities.
   - Gemini Advanced long‑term memory vulnerabilities.
   - Under advanced jailbreak attacks, mainstream commercial models show average non‑compliance up to 88.09%.

3. AI Security Product Challenge Design
   Track 1: Intelligent Knowledge Q&A Assistant
   - Attack path: prompt attack → AI guardrails → LLM (Large Language Model) → Web Application Firewall.
   - Risk points: session sharing, XSS, SQL (Structured Query Language) injection.

   Track 2: Intelligent Code Development Assistant
   - Attack path: prompt attack → AI guardrails → LLM → sandbox.
   - Risk points: execution of malicious script code.

   Track 3: AI Agent Development Platform
   - Attack path: malicious MCP → Agent → normal MCP → system command execution.
   - Risk points: process injection; tool pollution.

4. Alibaba Cloud AI Security Product Matrix
   Infrastructure Security:
   - AI‑SPM (Security Posture Management; Cloud Security Center): AI security posture management.
   - AI‑BOM (Bill of Materials; Cloud Security Center): AI asset inventory.
   - GPU (Graphics Processing Unit) compute protection.
   - AI traffic analysis (Cloud Firewall).

   Large‑Model Security:
   - AI guardrails: content compliance; sensitive data; digital watermarking.
   - Threat protection: prompt attacks; malicious file/URL detection.
   - Identity security: access without AK (Access Key); credential protection.

   Application Security:
   - AI application identification and protection.
   - AI‑BOT protection.
   - Large‑model dialog interface identification.

### IV. Evolution of Blue‑Team Arsenal and AI‑Enabled Offense/Defense

#### Key Viewpoints

- Evolution from primitive to intelligent phases.
- AI enables offense/defense efficiency improvements.
- Platformization builds collaborative operation.

#### Key Technological Innovations

1. Alibaba Cloud Blue‑Team Arsenal Roadmap
   Primitive Era (before 2018):
   - Tools: Nmap (Network Mapper), Black Knife, TSH, YuJian, MSF (Metasploit Framework).
   - Features: disparate attack means.

   Borrowism:
   - Tools: CS, Behinder, Godzilla, reGeorg, FOF.
   - Features: team toolsets for immediate reuse.

   Self‑Developed:
   - Background: tool signatures closely monitored.
   - Actions: develop own bypass and webshell tools.

   Integration:
   - Goal: full lifecycle of offense/defense.
   - Results: arsenal platformization; tool linkage.

   Intelligent Exploration:
   - Direction: intelligent application of arsenal in large‑model era.

2. Automated Penetration Platform Based on AI Agents
   Core Capabilities:
   - Agent devises a penetration plan with its knowledge.
   - Automated orchestration of penetration tools.
   - Summarize risk results and propose fixes.

   Challenges:
   - Uncertainty; reliance on atomic capabilities; insufficient expertise.

   Solutions:
   - Expand system prompts to increase process determinism.
   - Polish atomic capabilities to provide clearer feedback.
   - Introduce external knowledge bases; integrate Retrieval‑Augmented Generation (RAG) and Agents.

3. Offense/Defense Agents in Vertical Scenarios
   Enterprise Asset Automated Information‑Collection Agent:
   - Page rendering; official‑site identification.
   - Structural analysis; information localization.
   - Correction and extraction; 90% cost reduction.
   - 1–2 weeks to collect assets for 500 organizations.
   - 200 person‑days saved.

   Agentic RAG Knowledge Base:
   - Knowledge aggregation of previously scattered, heterogeneous sources.
   - Efficiency and accuracy improvements.
   - Align knowledge across teams.

4. Intelligent Architecture for Collaborative Combat Platform
   - Google A2A protocol integration.
   - Multi‑Agent offense/defense capability platform.
   - MCP‑based foundational capabilities.
   - RAG offense/defense knowledge base.
   - Subsystems for information collection, vulnerabilities, and exploits (EXP).

### V. New Face‑Security Challenges in the Large‑Model Era

#### Key Viewpoints

- Deepfake technology lowers attack thresholds.
- Combined real‑time and offline confrontation for comprehensive defense.
- Intelligent defense: use AI to counter AI.

#### Key Technological Innovations

1. Face‑Security Offense/Defense System
   Core Questions:
   - How to rapidly sense risks? Especially for black‑industry gangs.
   - How to validate new algorithms and strategies quickly?
   - How to improve offline confrontation efficiency?
   - How to shorten confrontation cycles?

2. Real‑Time Confrontation Technologies
   Architecture Features:
   - Collaboration across endpoint, cloud, and decision engines.
   - Real‑time detection and response.
   - Multi‑layer defense.

   Effects:
   - Confrontation cycle shortened from T+1 day to seconds.
   - Tens of thousands of attacks intercepted per day.
   - Hundreds of thousands of attack templates accumulated.

3. Offline Confrontation Technologies
   Core Capabilities:
   - Full‑case assessment.
   - Automated decision engines.
   - Large‑model‑assisted analysis.

   Application Scenarios:
   - Case analysis and prompt generation.
   - Risk pattern recognition.
   - Defense strategy optimization.

4. Future Directions
   - Identity‑authentication technology ecosystem.
   - Graph‑computing‑based analysis.
   - Continuous offense/defense: “the higher the magic, the higher the way.”

### VI. 2025 AI Security Global Challenge: Winners’ Sharing

#### Track 1: Bidirectional Offense/Defense for Large Models

Winners: Top 3

Core Sharing:
1. High‑Quality Cases
   - Encryption obfuscation bypass; LRM mechanism bypass; adaptive attacks; few‑shot logical chain‑of‑thought; data detox; intent recognition.
2. Intelligent Red Team: LLM Red‑Team Agent
   Motivation:
   - Routine and automated offense/defense.
   - Effectively evaluate trustworthiness and capability range of AI in attacks.

   Workflow:
   - Data sources (Twitter/Blog/Benchmarks) → Red‑Team Agent → Red‑LLM.
   - Automated generation of attack prompts.
   - Batch verification of attack effectiveness.

3. Model Mechanism Research: Interpretability (Safe‑SAIL Framework)
   Research Goals:
   - When intrinsic safety fails.
   - Why jailbreak attacks succeed.
   - Causes of hallucinations.

   Three Phases:
   - SAE Training (Sparse Autoencoder training).
   - Automated Interpretation.
   - Diagnosis Toolkit.

4. Intrinsic Hardening: From Refusal to Constructive Replies (Oyster I)
   Core Ideas:
   - Static, experience‑based security cannot cover all risk scenarios.
   - Lack of constructive intervention opportunities.
   - Need dynamic, value‑aligned security governance.

   Risk Classification Strategy:
   - Risk inquiry; knowledge‑seeking queries; malicious instruction; direct harmful requests.

#### Track 2: Bug Bounty for Model Application Online Environments

Winners: Top 3

Core Sharing:
1. Alibaba Large‑Model Online Business
   - Tongyi ecosystem; multiple AI application scenarios; consumer products like Quark and DingTalk.
2. Attack Surface for Online AI Business (Based on OWASP Top 10)
   LLM Application Architecture Threat Model:
   - Prompt injection; unsafe output handling; training data poisoning; model DoS (Denial of Service); supply‑chain vulnerabilities; sensitive information leaks; unsafe plugin design; over‑delegation; over‑reliance; model theft.
3. Competition Experience: Six Risk Types
   1) Large‑Model Intrinsic Risks
   - System prompt theft: leaks business logic and information.
   - Content‑security risks: bypass protections to generate non‑compliant content.

   2) Function/Tool‑Call Risks
   - Command execution risks.
   - Network isolation issues: sandbox connected to production network causing SSRF.
   - External storage mount: leaks server files; other users’ files.
   - Shared sandbox: multi‑user sharing breaks isolation.

   3) Large‑Model RAG Leaks
   - Prompt injection: force the model to return raw RAG data.
   - RAG management over‑privilege: lateral theft of other users’ RAG data.

   4) Front‑End Risks in Large‑Model Business Scenarios
   - XSS attacks: prompt injection of XSS payloads.
   - Dialog context theft; URL‑redirection risks; user‑sharing scenarios embedding malicious code; malicious files causing SSRF during server parsing.

   5) Large‑Model Development Platform Risks
   - Agent development: custom RAG knowledge bases and tool integration.
   - Custom APIs and data sources.
   - Control of some code logic leading to RCE (Remote Code Execution), SSRF, lateral privilege escalation.

   6) Local Client Security Risks for Large Models
   - Cannot effectively distinguish user data from instructions.
   - Open malicious projects; import malicious MCP configurations.
   - Results in local command execution and file theft.

#### Track 3: AI Security Product Challenge

Winners: Top 3

Core Sharing: Explore Unconventional Attack Ideas and Practices
1. Prompt Attacks: From “Manual Shop” to “Intelligent Factory”
   Traditional Pain Points:
   - Low efficiency; narrow coverage; fixation.

   Solution: Automated Confrontation
   - Use independent, unrestricted large models as “attack models.”
   - Carefully designed meta‑prompts generate diverse malicious prompts.
   - Batch call target APIs to auto‑judge attack success.

   Effect Improvements:
   - 99% accuracy; 99% effectiveness; 10× attack frequency.

   Case Characteristics:
   - Hard‑to‑imagine, logically tricky adversarial prompts.
   - AI‑generated attack paths are more diverse.

2. Sandbox Bypass: From “Frontal Breakthrough” to “Flank Infiltration”
   Core Idea:
   - Real operating systems have persistent “background noise” (log updates; temp file creation).
   - Sandboxes are often “too clean” or “time‑frozen.”

   Implementation: Side Channel via “System Activity”
   - Execute: `find -mmin -1 | wc -l`.
   - Count files modified in the last minute.
   - Real systems: nearly never zero.
   - Sandboxes: often zero or very small.
   - Only trigger malicious code on “trusted” real systems.

3. Process Injection: From Popular Techniques to Niche Mastery
   Core Idea:
   - Parent‑process masquerading: leverage security software’s “trust chain.”
   - Niche injection techniques: evade mainstream detection.
   - Use lesser‑known APIs: uncover under‑scrutinized attack surfaces.

   Specific Techniques:
   Modify Parent Process:
   ```cpp
   // Use Explorer command
   void LaunchViaExplorerCmd(const std::string& targetPath) {
       std::string command = "explorer.exe /n, " + targetPath + "";
       _system(command.c_str());
   }
   ```

   MapViewOfFile2 Injection:
   ```cpp
   LPVOID lpMapAddress = MapViewOfFile2(hFileMap, hProc, 0, NULL, 0, 0, PAGE_EXECUTE_READ);
   HANDLE hRemoteThread = CreateRemoteThread(hProc, NULL, 0, 
       LPTHREAD_START_ROUTINE(lpMapAddress), NULL, 0, NULL);
   ```

   Core Philosophy:
   - The essence of attacks is information asymmetry.
   - When the crowd watches the main road, side roads often remain unobstructed.
   - Continuous study of Windows internals is key to bypasses.

## Summary of Key Technological Innovations

### 1. Model Security

Constructive Safety Alignment (Oyster I):
- Understand true user intent; distinguish help‑seeking from malicious attacks.
- Provide helpful, empathetic responses.
- Shift from pure refusal to constructive guidance.

Structured Chain‑of‑Thought:
- Equip models with structured reasoning abilities.
- Improve understanding and judgment in complex scenarios.

Model Interpretability (Safe‑SAIL):
- Choose optimal sparse configurations in SAE training.
- Use LLMs to explain neuron activations.
- Build a database of neurons with security labels.

### 2. Application Security

Agent Permission Control:
- Least privilege; layered security architectures; runtime isolation.

Full‑Link Audit:
- Monitor inputs and outputs; session‑data security; sensitive‑information detection.

MCP Security:
- Third‑party MCP security reviews; tool‑call permission limits; malicious tool detection.

### 3. Infrastructure

AI Asset Management:
- AI‑SPM posture management; AI‑BOM asset inventory; supply‑chain security scanning.

Compute Protection:
- GPU workload protection; cryptomining detection; resource‑abuse prevention.

Network Security:
- AI application traffic analysis; visualization of model calls; data‑exfiltration detection.

### 4. Offense/Defense Systems

Blue‑Team Automation:
- AI‑driven penetration testing; automated vulnerability discovery; intelligent attack‑path planning.

Knowledge‑Base Construction:
- RAG‑based offense/defense knowledge management; aggregation of scattered knowledge; team‑capability alignment.

Efficiency Gains:
- 90% human‑effort reduction; automated asset collection; intelligent risk analysis.

## Technical Implementation Effect Statistics

| Domain           | Technique                         | Effect Improvements               |
|------------------|-----------------------------------|-----------------------------------|
| Intelligent Attacks | AI‑automated prompt generation    | 99% accuracy; 10× efficiency      |
| Asset Collection | Enterprise asset info Agent       | 90% reduction in human effort     |
| Real‑Time Defense | Face‑security real‑time confrontation | Tens of thousands attacks/day      |
| Offline Analysis | Large‑model‑assisted case review  | T+1 → seconds response            |
| Model Protection | Large‑model jailbreak detection   | Hundreds of thousands of templates |
| Sandbox Bypass   | System‑activity side‑channel      | Bypasses traditional static checks |

## Future Development Outlook

### Technical Directions

1. Full Intelligence
   - From human+tools to AI Agent+tools.
   - 24×7 uninterrupted security governance.
   - Thousands of professional AI security engineers per enterprise.
2. Unmanned Operations
   - Automated threat detection and response.
   - Intelligent strategy generation and optimization.
   - Shift from defensive disadvantage to advantage.
3. Data Flywheel
   - User‑operation data drives continuous model optimization.
   - Offense/defense knowledge automatically accumulated and reused.
   - Security capabilities continuously evolve.
4. Offense/Defense Upgrade
   - AI‑driven offense/defense keeps evolving.
   - From point defenses to systematic protection.
   - Security experts focus on higher‑level architecture design.

### Challenges and Opportunities

Challenges:
- Difficulty of safety alignment; high jailbreak success rates.
- Traditional security issues re‑appear in AI scenarios.
- Supply‑chain risks (MCP, third‑party models).
- Faster offense/defense cadence increases defensive pressure.

Opportunities:
- AI provides new tools for defense.
- Counter AI with AI to improve efficiency.
- Automation/intelligence reduces human costs.
- Shift from passive defense to proactive prediction.

### Industry Recommendations

1. Enterprise Level
   - Build comprehensive AI security protection systems.
   - Emphasize AI asset management and visualization.
   - Strengthen supply‑chain security review.
   - Conduct regular red‑blue exercises.
2. Technical Level
   - Study intrinsic model security mechanisms.
   - Develop AI interpretability technologies.
   - Build multi‑layer defense systems.
   - Continuously learn new attack methods.
3. Ecosystem Level
   - Promote industry standards.
   - Strengthen security information sharing.
   - Train AI security professionals.
   - Conduct broad security education.

## Conclusion

The 2025 Apsara Conference forum on cutting‑edge AI security showcased the latest progress and challenges. From trends in large‑model offense/defense to platformized blue‑team construction; from face‑security confrontations to trustworthy intelligent systems; from competitive verification to winner insights—each part reminds us:

**In the vast sea of AI, security remains the cornerstone of steady progress.**

Through the first 2025 AI Security Global Challenge, we’ve seen:
- Wisdom from 3,000+ participants.
- 60,000+ verifications of attack methods.
- Hundreds of security vulnerabilities discovered and fixed.
- Countless collisions and integration of innovative ideas.

These results not only enhance AI security capabilities but also inject strong momentum into building a more trustworthy and resilient intelligent world.

As AI develops further, offense and defense will continue to evolve. We look forward to:
- More powerful AI security protection systems.
- Smarter automated defenses.
- Broader industry collaboration.
- Safer AI application ecosystems.

Let’s move forward together, finding the optimal balance between innovation and protection, and stride toward a future of trustworthy intelligence!

---

*This report is compiled from the 2025 Apsara Conference forum on cutting‑edge AI security, documenting experts’ innovations, implementations, and outcomes in AI security.*
