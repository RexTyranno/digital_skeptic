import requests
from bs4 import BeautifulSoup
import nltk
from textblob import TextBlob
import re
import sys
from collections import Counter
import os
import spacy
from newspaper import Article
import warnings
import json
import subprocess

# Suppress newspaper warnings
warnings.filterwarnings('ignore')

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Warning: spaCy English model not found. Install with: python -m spacy download en_core_web_sm")
    print("Falling back to regex-based entity extraction.")
    nlp = None

# Check for Ollama availability
def check_ollama_available():
    """Check if Ollama is available and has required model"""
    try:
        result = subprocess.run(['ollama', 'list'], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            # Check if tinyllama or similar model is available
            models = result.stdout.lower()
            if any(model in models for model in ['tinyllama', 'llama', 'mistral', 'phi']):
                return True
    except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
        pass
    return False

# Initialize Ollama availability
OLLAMA_AVAILABLE = check_ollama_available()
if OLLAMA_AVAILABLE:
    print("✓ Ollama detected - Enhanced LLM analysis available")
else:
    print("ℹ Ollama not detected - Using standard analysis (install Ollama + tinyllama for enhanced features)")

class DigitalSkeptic:
    def __init__(self):
        self.emotional_words = [
            'devastating', 'groundbreaking', 'shocking', 'unprecedented',
            'alarming', 'outrageous', 'remarkable', 'extraordinary',
            'crisis', 'disaster', 'revolutionary', 'historic',
            # Additional emotional words
            'explosive', 'bombshell', 'stunning', 'incredible',
            'unbelievable', 'catastrophic', 'sensational', 'dramatic'
        ]
        
        self.hedge_words = [
            'allegedly', 'reportedly', 'sources say', 'claims',
            'according to', 'appears to', 'seems to', 'might',
            'could be', 'may have', 'possibly', 'potentially'
        ]
        
        self.claim_indicators = [
            'announced', 'confirmed', 'revealed', 'reported',
            'stated', 'declared', 'found', 'discovered',
            'unveiled', 'disclosed', 'established', 'determined'
        ]
        
        # Advanced bias detection patterns
        self.bias_patterns = {
            'cherry_picking': [
                'only shows', 'conveniently ignores', 'fails to mention',
                'leaves out', 'selectively reports'
            ],
            'false_dichotomy': [
                'either', 'only two options', 'must choose',
                'no other choice', 'black and white'
            ],
            'loaded_questions': [
                'why does', 'how can', 'when will',
                'what makes you think', 'dont you think'
            ],
            'appeal_to_emotion': [
                'think of the children', 'for our safety',
                'protect our', 'defend our', 'save our'
            ],
            'bandwagon': [
                'everyone knows', 'most people', 'widely accepted',
                'popular opinion', 'consensus shows'
            ],
            'strawman': [
                'opponents claim', 'critics say', 'some argue',
                'detractors believe', 'skeptics maintain'
            ]
        }

    def scrape_article(self, url):
        """Scrape article from URL with fallback to local file"""
        try:
            # First, try using newspaper library for better article extraction
            article = Article(url)
            article.download()
            article.parse()
            
            # Get title and text from newspaper
            title = article.title if article.title else 'Unknown Article'
            text = article.text if article.text else ''
            
            # Clean up text
            text = re.sub(r'\s+', ' ', text.strip())
            
            # Validate article content
            if len(text) < 200 or not title:
                raise Exception("Article extraction insufficient, trying fallback method")
            
            # Limit length for analysis
            text = text[:8000]
            
            print(f"Successfully extracted article: {len(text)} characters")
            return title, text
            
        except Exception as e:
            print(f"Newspaper extraction failed: {e}")
            print(f"Error details: {type(e).__name__}: {str(e)}")
            print("Trying BeautifulSoup fallback...")
            
            # Fallback to improved BeautifulSoup extraction
            try:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                response = requests.get(url, headers=headers, timeout=15)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Remove unwanted elements
                for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'menu']):
                    element.decompose()
                
                # Extract title
                title_tag = soup.find('title')
                title = title_tag.text.strip() if title_tag else 'Unknown Article'
                
                # Try to find main content area first
                main_content = None
                
                # Look for common article containers
                article_selectors = [
                    'article', '[role="main"]', '.article-content', '.post-content', 
                    '.entry-content', '.content', '#content', '.article-body',
                    '.story-content', '.news-content'
                ]
                
                for selector in article_selectors:
                    content_elem = soup.select_one(selector)
                    if content_elem:
                        main_content = content_elem
                        break
                
                # If no main content found, fall back to all paragraphs
                if main_content:
                    paragraphs = main_content.find_all('p')
                else:
                    paragraphs = soup.find_all('p')
                
                # Extract and clean text
                text_parts = []
                for p in paragraphs:
                    p_text = p.get_text().strip()
                    if len(p_text) > 20:  # Skip very short paragraphs (likely nav/ads)
                        text_parts.append(p_text)
                
                text = ' '.join(text_parts)
                text = re.sub(r'\s+', ' ', text)
                text = text[:8000]  # Limit length
                
                if len(text) < 200:
                    raise Exception("Article too short or extraction failed")
                
                print(f"BeautifulSoup extraction successful: {len(text)} characters")
                return title, text
                
            except Exception as e2:
                print(f"BeautifulSoup extraction also failed: {e2}")
                print(f"Error details: {type(e2).__name__}: {str(e2)}")
                print("Falling back to sample article...")
                return self._load_fallback_article()

    def _load_fallback_article(self):
        """Load sample article from local file"""
        sample_content = """
        TITLE: New Climate Policy Sparks Heated Debate

        The government announced sweeping new climate regulations yesterday that environmental groups are calling "groundbreaking" while industry leaders denounce them as "economically devastating."

        The new policies, which will take effect next year, require a 40% reduction in carbon emissions by 2030. Environmental activist Jane Smith called the move "unprecedented and necessary for our planet's survival."

        However, industry spokesperson John Doe claimed the regulations would "destroy thousands of jobs" and called them "unrealistic and poorly planned." He argued that the timeline is "impossible to meet without massive economic disruption."

        The announcement comes after months of closed-door negotiations between government officials and various stakeholders. Sources close to the negotiations say there was "intense disagreement" about the implementation timeline.

        Critics point out that similar policies in neighboring countries have faced significant challenges. The government has not yet released detailed implementation plans or cost estimates.
        """
        
        # Try to read from test file first, then sample file
        for filename in ['test_article.txt', 'sample_article.txt']:
            if os.path.exists(filename):
                with open(filename, 'r', encoding='utf-8') as f:
                    content = f.read()
                    lines = content.split('\n')
                    title = lines[0].replace('TITLE:', '').strip() if lines else 'Sample Article'
                    text = '\n'.join(lines[1:]).strip() if len(lines) > 1 else content
                    break
        else:
            lines = sample_content.strip().split('\n')
            title = lines[0].replace('TITLE:', '').strip()
            text = '\n'.join(lines[1:]).strip()
            
        return title, text

    def extract_core_claims(self, text):
        """Extract main factual claims from the article"""
        sentences = nltk.sent_tokenize(text)
        claims = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:  # Skip very short sentences
                continue
                
            # Look for sentences with claim indicators
            for indicator in self.claim_indicators:
                if indicator in sentence.lower():
                    claims.append(sentence)
                    break
            
            # Look for sentences with numbers/statistics
            if re.search(r'\d+%|\d+\s*(million|billion|thousand|percent)', sentence):
                claims.append(sentence)
                
            # Look for quoted statements
            if '"' in sentence and any(word in sentence.lower() for word in ['said', 'stated', 'claimed']):
                claims.append(sentence)
        
        # Remove duplicates and limit to top 5
        unique_claims = list(dict.fromkeys(claims))[:5]
        
        if not unique_claims:
            # Fallback: take first few substantive sentences
            substantive = [s for s in sentences if len(s) > 30 and not s.startswith('The')][:3]
            unique_claims = substantive
            
        return unique_claims

    def analyze_language_tone(self, text):
        """Analyze the language and tone of the article"""
        blob = TextBlob(text)
        sentiment = blob.sentiment
        
        # Count emotional words
        text_lower = text.lower()
        emotional_count = sum(1 for word in self.emotional_words if word in text_lower)
        
        # Count hedge words
        hedge_count = sum(1 for word in self.hedge_words if word in text_lower)
        
        # Analyze tone
        if sentiment.polarity > 0.3:
            tone = "strongly positive and potentially biased"
        elif sentiment.polarity < -0.3:
            tone = "strongly negative and potentially biased"
        elif sentiment.polarity > 0.1:
            tone = "mildly positive"
        elif sentiment.polarity < -0.1:
            tone = "mildly negative"
        else:
            tone = "relatively neutral"
        
        # Emotional language assessment
        if emotional_count > 5:
            emotional_assessment = "heavily uses emotionally charged language"
        elif emotional_count > 2:
            emotional_assessment = "contains some emotionally charged terms"
        else:
            emotional_assessment = "uses relatively neutral language"
        
        # Certainty assessment
        if hedge_count > 3:
            certainty = "frequently uses qualifying language, suggesting uncertainty"
        elif hedge_count > 0:
            certainty = "includes some qualifying language"
        else:
            certainty = "presents information with high certainty"
        
        analysis = f"The article appears {tone} (sentiment score: {sentiment.polarity:.2f}), {emotional_assessment}, and {certainty}."
        
        if emotional_count > 3 or abs(sentiment.polarity) > 0.4:
            analysis += " This suggests the piece may be more opinion-oriented than purely factual reporting."
            
        return analysis

    def identify_red_flags(self, text):
        """Identify potential bias indicators and red flags"""
        red_flags = []
        text_lower = text.lower()
        
        # Check for anonymous sources
        anonymous_patterns = ['sources say', 'according to sources', 'insider', 'anonymous']
        anonymous_count = sum(text_lower.count(pattern) for pattern in anonymous_patterns)
        if anonymous_count > 2:
            red_flags.append(f"Heavy reliance on anonymous sources ({anonymous_count} instances)")
        
        # Check for missing attribution
        unattributed_claims = []
        sentences = nltk.sent_tokenize(text)
        for sentence in sentences:
            if any(indicator in sentence.lower() for indicator in self.claim_indicators):
                if not any(attr in sentence.lower() for attr in ['according to', 'said', 'stated', 'reported by']):
                    if len(sentence) > 30:
                        unattributed_claims.append(sentence[:50] + "...")
        
        if len(unattributed_claims) > 2:
            red_flags.append("Multiple claims made without clear attribution")
        
        # Check for loaded language
        emotional_count = sum(1 for word in self.emotional_words if word in text_lower)
        if emotional_count > 4:
            emotional_words_found = [word for word in self.emotional_words if word in text_lower]
            red_flags.append(f"Frequent use of loaded terminology: {', '.join(emotional_words_found[:3])}")
        
        # Check for missing opposing viewpoints
        opposing_indicators = ['however', 'but', 'critics', 'opponents', 'disagree', 'counter']
        opposing_count = sum(1 for indicator in opposing_indicators if indicator in text_lower)
        if opposing_count < 2 and len(text) > 500:
            red_flags.append("Limited presentation of opposing viewpoints or counterarguments")
        
        # Check for missing data sources
        data_claims = re.findall(r'\d+%|\d+\s*(percent|million|billion)', text)
        if len(data_claims) > 2 and 'study' not in text_lower and 'research' not in text_lower:
            red_flags.append("Statistical claims made without citing specific studies or research")
        
        if not red_flags:
            red_flags.append("No obvious red flags detected in this analysis")
            
        return red_flags

    def generate_verification_questions(self, text, title):
        """Generate dynamic, claim-specific questions to force deeper investigation"""
        questions = []
        
        # Extract core claims for targeted questions
        core_claims = self.extract_core_claims(text)
        
        # Extract entities for targeted questions
        entities = self._extract_entities(text)
        main_entities = entities[:3] if entities else []
        
        # 1. Generate questions targeting specific numerical claims
        numerical_claims = re.findall(r'(\d+(?:\.\d+)?)\s*(%|percent|million|billion|thousand)', text, re.IGNORECASE)
        if numerical_claims:
            for number, unit in numerical_claims[:2]:  # Limit to first 2
                context = self._find_claim_context(text, f"{number}{unit}")
                if context:
                    questions.append(f"What is the original source and methodology behind the claim that '{context.strip()}'? Can you verify this statistic independently?")
        
        # 2. Generate questions for unsupported claims
        unsupported_claims = self._identify_unsupported_claims(text)
        if unsupported_claims:
            claim = unsupported_claims[0][:100] + "..." if len(unsupported_claims[0]) > 100 else unsupported_claims[0]
            questions.append(f"What evidence exists to support the assertion: '{claim}'? What would credible sources need to provide to verify this?")
        
        # 3. Generate questions targeting anonymous sources
        anonymous_patterns = ['sources say', 'according to sources', 'insider claims', 'sources close to']
        anonymous_found = [pattern for pattern in anonymous_patterns if pattern in text.lower()]
        if anonymous_found:
            questions.append(f"Given the reliance on anonymous sources ({', '.join(anonymous_found)}), what independent verification can you find? What motivations might these unnamed sources have?")
        
        # 4. Generate entity-specific credibility questions
        if main_entities:
            primary_entity = main_entities[0]
            entity_context = self._find_claim_context(text, primary_entity)
            if entity_context:
                questions.append(f"What are {primary_entity}'s potential conflicts of interest, funding sources, and track record on similar issues? How might this influence the credibility of: '{entity_context[:80]}...'?")
        
        # 5. Generate questions targeting logical fallacies
        detected_fallacies = self._detect_bias_patterns(text)
        if detected_fallacies:
            fallacy_type, examples = detected_fallacies[0]
            questions.append(f"This article shows signs of {fallacy_type.replace('_', ' ')} (e.g., '{examples[0]}'). What alternative perspectives or nuances might be missing from this framing?")
        
        # 6. Generate missing context questions based on topic analysis
        missing_context_q = self._generate_missing_context_question(text, title)
        if missing_context_q:
            questions.append(missing_context_q)
        
        # 7. Generate temporal verification questions for recent claims
        temporal_claims = re.findall(r'(yesterday|today|this week|recently|just announced|breaking)', text, re.IGNORECASE)
        if temporal_claims:
            questions.append(f"For the time-sensitive claims in this article, what has developed since publication? Are there updates or corrections from the original sources?")
        
        # Enhance questions with LLM if available
        if OLLAMA_AVAILABLE and questions:
            print("Enhancing questions with local LLM...")
            questions = self._enhance_questions_with_llm(text, questions, title)
        
        # Limit to 3-4 most relevant questions
        return questions[:4]

    def _extract_entities(self, text):
        """Extract named entities using spaCy if available, fallback to regex"""
        if nlp is not None:
            # Use spaCy for better entity recognition
            doc = nlp(text)
            entities = []
            
            for ent in doc.ents:
                if ent.label_ in ['PERSON', 'ORG', 'GPE']:  # People, Organizations, Locations
                    entities.append(ent.text)
            
            # Count occurrences and return most common
            entity_counts = Counter(entities)
            return [entity for entity, count in entity_counts.most_common()]
        else:
            # Fallback to regex-based extraction
            entities = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b', text)
            entity_counts = Counter(entities)
            return [entity for entity, count in entity_counts.most_common()]

    def _find_claim_context(self, text, claim_term):
        """Find the sentence context around a specific claim or term"""
        sentences = nltk.sent_tokenize(text)
        for sentence in sentences:
            if claim_term.lower() in sentence.lower():
                # Return the sentence, cleaned up
                return sentence.strip()
        return None

    def _identify_unsupported_claims(self, text):
        """Identify claims that appear to lack proper attribution or support"""
        unsupported = []
        sentences = nltk.sent_tokenize(text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 30:  # Skip very short sentences
                continue
            
            # Check if sentence makes a claim (has claim indicators)
            has_claim = any(indicator in sentence.lower() for indicator in self.claim_indicators)
            
            # Check if sentence has proper attribution
            has_attribution = any(attr in sentence.lower() for attr in 
                ['according to', 'said', 'stated', 'reported by', 'study shows', 
                 'research indicates', 'data from', 'survey found'])
            
            # Check if it's a statistical claim
            has_stats = bool(re.search(r'\d+%|\d+\s*(percent|million|billion)', sentence))
            
            # Flag as unsupported if it makes claims without attribution
            if (has_claim or has_stats) and not has_attribution and len(sentence) > 50:
                unsupported.append(sentence)
        
        return unsupported[:3]  # Return top 3

    def _detect_bias_patterns(self, text):
        """Detect specific bias patterns and return examples"""
        detected = []
        text_lower = text.lower()
        
        for bias_type, patterns in self.bias_patterns.items():
            found_patterns = []
            for pattern in patterns:
                if pattern in text_lower:
                    # Find the actual sentence containing this pattern
                    sentences = nltk.sent_tokenize(text)
                    for sentence in sentences:
                        if pattern in sentence.lower():
                            found_patterns.append(sentence.strip()[:100])
                            break
            
            if found_patterns:
                detected.append((bias_type, found_patterns))
        
        return detected[:2]  # Return top 2 bias patterns

    def _generate_missing_context_question(self, text, title):
        """Generate a question about potentially missing context based on article content"""
        text_lower = text.lower()
        
        # Analyze topic to suggest missing context
        if any(term in text_lower for term in ['climate', 'environment', 'carbon', 'emissions']):
            return "What are the broader economic, social, and scientific contexts surrounding this climate-related claim? Are there peer-reviewed studies or economic analyses that provide additional perspective?"
        
        elif any(term in text_lower for term in ['election', 'vote', 'candidate', 'poll']):
            return "What is the broader electoral context, including polling methodologies, sample sizes, and how this compares to historical trends or other recent polls?"
        
        elif any(term in text_lower for term in ['health', 'medical', 'drug', 'treatment', 'disease']):
            return "What peer-reviewed medical research supports these health claims? Are there regulatory approvals, clinical trial data, or contradictory studies that should be considered?"
        
        elif any(term in text_lower for term in ['economic', 'market', 'financial', 'stock', 'economy']):
            return "What are the underlying economic indicators, market conditions, and expert analyses that provide broader context to these financial claims?"
        
        elif any(term in text_lower for term in ['crime', 'police', 'arrest', 'investigation']):
            return "What official police reports, court documents, or legal proceedings can provide verification of these crime-related claims?"
        
        else:
            # Generic missing context question
            return "What stakeholders, expert opinions, or data sources might provide alternative perspectives or additional context to this issue?"

    def _query_ollama(self, prompt, model='tinyllama'):
        """Query Ollama local LLM for enhanced analysis"""
        if not OLLAMA_AVAILABLE:
            return None
        
        try:
            # Prepare the request
            data = {
                'model': model,
                'prompt': prompt,
                'stream': False
            }
            
            response = requests.post('http://localhost:11434/api/generate', 
                                   json=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '').strip()
        except (requests.RequestException, json.JSONDecodeError, Exception):
            pass
        
        return None

    def _enhance_questions_with_llm(self, text, standard_questions, title):
        """Use LLM to enhance and generate additional targeted questions"""
        if not OLLAMA_AVAILABLE or len(standard_questions) == 0:
            return standard_questions
        
        # Create a focused prompt for question enhancement
        prompt = f"""Based on this news article titled "{title}", analyze the following text and generate 2-3 highly specific investigative questions that would force readers to dig deeper into the claims made.

Article excerpt: {text[:1000]}...

Current questions: {chr(10).join(f'{i+1}. {q}' for i, q in enumerate(standard_questions[:3]))}

Generate 2-3 additional questions that are:
1. Specific to claims made in THIS article
2. Designed to reveal potential misinformation or bias
3. Focus on verifiable facts that can be independently checked
4. Target any suspicious statistics, unnamed sources, or logical gaps

Format as numbered list:"""

        llm_response = self._query_ollama(prompt)
        
        if llm_response:
            # Extract questions from LLM response
            enhanced_questions = []
            lines = llm_response.split('\n')
            
            for line in lines:
                line = line.strip()
                # Look for numbered questions
                if re.match(r'^\d+\.\s+', line):
                    question = re.sub(r'^\d+\.\s+', '', line).strip()
                    if len(question) > 20 and '?' in question:
                        enhanced_questions.append(question)
            
            # Combine standard and LLM-enhanced questions, avoiding duplicates
            combined = standard_questions.copy()
            for eq in enhanced_questions[:2]:  # Limit LLM additions
                if not any(eq[:30].lower() in sq.lower() for sq in combined):
                    combined.append(eq)
            
            return combined[:6]  # Limit total questions
        
        return standard_questions

    def _get_llm_enhanced_analysis(self, text, title):
        """Get additional insights from LLM about potential issues with the article"""
        if not OLLAMA_AVAILABLE:
            return None
        
        prompt = f"""Analyze this news article for potential bias, misinformation patterns, or logical fallacies:

Title: {title}
Text: {text[:1500]}...

Identify the top 2-3 most concerning issues with this article's presentation, focusing on:
- Logical fallacies or biased reasoning
- Unsupported claims or missing evidence
- Manipulative language or framing
- Missing perspectives or context

Provide a brief, factual analysis in 2-3 sentences per issue:"""

        return self._query_ollama(prompt)

    def generate_report(self, title, text):
        """Generate the complete critical analysis report"""
        print("Analyzing article...")
        
        core_claims = self.extract_core_claims(text)
        language_analysis = self.analyze_language_tone(text)
        red_flags = self.identify_red_flags(text)
        verification_questions = self.generate_verification_questions(text, title)
        
        # Get LLM-enhanced analysis if available
        llm_analysis = None
        if OLLAMA_AVAILABLE:
            print("Getting enhanced analysis from local LLM...")
            llm_analysis = self._get_llm_enhanced_analysis(text, title)
        
        # Format the report
        report = f"""# Critical Analysis Report for: {title}

### Core Claims
"""
        for claim in core_claims:
            report += f"* {claim}\n"
        
        report += f"""
### Language & Tone Analysis
{language_analysis}

### Potential Red Flags
"""
        for flag in red_flags:
            report += f"* {flag}\n"
        
        # Add LLM insights if available
        if llm_analysis:
            report += f"""
### Enhanced AI Analysis
{llm_analysis}
"""
        
        report += f"""
### Verification Questions
"""
        for i, question in enumerate(verification_questions, 1):
            report += f"{i}. {question}\n"
        
        # Add footer with analysis mode
        analysis_mode = "Enhanced (Local LLM + Advanced NLP)" if OLLAMA_AVAILABLE else "Standard (Advanced NLP)"
        report += f"\n---\n*Analysis Mode: {analysis_mode}*"
        
        return report

def main():
    skeptic = DigitalSkeptic()
    
    # Get URL from user
    if len(sys.argv) > 1:
        # Check for sample flag
        if sys.argv[1] in ['--sample', '-s', 'sample']:
            url = ""
        else:
            url = sys.argv[1]
    else:
        # Check if running in an interactive terminal
        try:
            if sys.stdin.isatty():
                # Interactive mode - prompt for input with timeout handling
                try:
                    url = input("Enter the URL of a news article (or press Enter for sample): ").strip()
                except (EOFError, KeyboardInterrupt):
                    url = ""
            else:
                # Non-interactive mode or piped input - try to read from stdin
                try:
                    url = sys.stdin.read().strip()
                except:
                    url = ""
        except:
            # Fallback - assume non-interactive
            url = ""
    
    if not url:
        print("Using sample article...")
        title, text = skeptic._load_fallback_article()
    else:
        title, text = skeptic.scrape_article(url)
    
    print(f"\nAnalyzing: {title}\n")
    
    # Generate analysis
    report = skeptic.generate_report(title, text)
    
    # Save to file
    output_file = 'critical_analysis_report.md'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Analysis complete! Report saved to {output_file}")
    print("\n" + "="*50)
    print(report)

if __name__ == "__main__":
    main()