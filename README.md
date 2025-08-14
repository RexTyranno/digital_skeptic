# Digital Skeptic

A critical analysis tool for news articles that helps identify potential bias, misinformation, and questionable claims using advanced natural language processing.

## Overview

Digital Skeptic analyzes news articles to provide:
- **Core Claims Extraction** - Identifies main factual assertions
- **Language & Tone Analysis** - Detects emotional language and bias patterns
- **Red Flag Detection** - Spots potential credibility issues
- **Verification Questions** - Generates targeted questions for fact-checking

## Design Decisions

This tool was designed with **accessibility and ease of use** in mind:

- **No API Keys Required** - Works completely offline
- **No Heavy Dependencies** - Uses efficient NLP libraries
- **No Memory-Intensive Models** - Runs on standard hardware
- **Privacy-First** - All analysis happens locally

The core functionality relies on proven NLP techniques (NLTK, spaCy, TextBlob) rather than requiring users to set up complex AI infrastructure or pay for API access.

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Virtual environment (recommended)

### Quick Start

1. **Clone and setup environment:**
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm
```

2. **Run the application:**
```bash
# Analyze a URL
python main.py

# Use sample article for testing
python main.py --sample
```

## Advanced Analysis- optional

For users who want **additional AI-powered insights**, Ollama integration is available but **requires manual installation**:

### Installing Ollama (Optional Enhancement)

⚠️ **Note:** Ollama is not automatically installed and requires manual setup:

1. **Download Ollama:**
   - Visit https://ollama.ai/
   - Download the Windows/macOS/Linux installer
   - Run the installer as Administrator

2. **Install a model:**
```bash
# Lightweight option (recommended)
ollama pull tinyllama

# Alternative models
ollama pull phi3        # Microsoft Phi-3 (balanced)
ollama pull llama3.2    # Meta Llama (more powerful)
```

3. **Enhanced features when available:**
   - Advanced bias pattern detection
   - LLM-generated verification questions
   - Deeper logical fallacy analysis

## Usage Examples

### Basic Analysis
```bash
python main.py https://news-site.com/article
```

### Sample Article Testing
```bash
python main.py --sample
```

### Output
The tool generates a comprehensive report saved as `critical_analysis_report.md` with:
- Extracted core claims
- Language tone assessment
- Identified red flags
- Targeted verification questions

## Future Improvements

Planned enhancements include:

- **Wikipedia Integration** - Automatic fact-checking of statistics and claims against Wikipedia articles
- **Source Verification** - Cross-reference claims with original sources
- **Statistical Validation** - Verify numerical claims against authoritative datasets
- **Advanced Fallacy Detection** - More sophisticated logical reasoning analysis

## Technical Details

### Core Dependencies
- **NLTK** - Natural language processing
- **spaCy** - Named entity recognition
- **TextBlob** - Sentiment analysis
- **BeautifulSoup4** - Web scraping
- **newspaper3k** - Article extraction

### Analysis Pipeline
1. **Content Extraction** - Clean article text extraction
2. **Claim Identification** - Statistical and factual assertion detection
3. **Sentiment Analysis** - Emotional language assessment
4. **Entity Recognition** - Key people/organizations identification
5. **Bias Detection** - Pattern matching for common fallacies
6. **Question Generation** - Targeted verification queries