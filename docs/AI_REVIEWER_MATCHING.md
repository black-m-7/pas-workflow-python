# AI-Powered Reviewer Matching Implementation

## Overview
The AI reviewer matching system will be implemented as a sophisticated multi-criteria algorithm that combines Natural Language Processing, machine learning, and business logic to automatically match manuscripts with the most suitable reviewers. This system is designed to achieve >90% matching accuracy while balancing expertise, performance, availability, and conflict detection.

## Architecture & Components

### 1. Data Infrastructure (Already Implemented)
- **ReviewerProfile Model**: 768-dimensional semantic vectors, expertise keywords, research area weights
- **ReviewAssignment Model**: AI match scores (0.0-1.0) and reasoning storage
- **Performance Tracking**: Review completion rates, quality scores, timeliness metrics
- **Conflict Detection**: Institutional and publication history tracking

### 2. Google Cloud AI Services Integration
- **Vertex AI**: Custom reviewer matching models and training infrastructure
- **Natural Language API**: Text analysis, keyword extraction, and sentiment analysis
- **Cloud Tasks**: Background processing for computationally intensive matching operations

### 3. AI Services Layer Implementation
Create new Django app `apps/ai/` with:
- **TextAnalysisService**: Manuscript content processing and feature extraction
- **ReviewerMatchingService**: Core matching algorithm implementation
- **ModelTrainingService**: Continuous learning and model improvement
- **VectorSimilarityService**: Semantic similarity calculations

## Multi-Criteria Scoring Algorithm

The system implements the weighted scoring model from PLANNING.md:

### Expertise Matching (40% weight)
- **Cosine similarity** between manuscript and reviewer semantic vectors
- **Keyword overlap analysis** with TF-IDF weighting
- **Research area compatibility** scoring
- **Publication venue alignment**

```python
def calculate_expertise_score(manuscript, reviewer):
    """Calculate expertise matching score (0.0-1.0)"""
    
    # Semantic vector similarity (50% of expertise score)
    semantic_score = cosine_similarity(
        manuscript.semantic_vector,
        reviewer.reviewer_profile.semantic_vector
    )
    
    # Keyword overlap with TF-IDF weighting (30%)
    keyword_score = calculate_keyword_overlap(
        manuscript.keywords,
        reviewer.reviewer_profile.expertise_keywords
    )
    
    # Research area compatibility (20%)
    area_score = calculate_research_area_match(
        manuscript.research_areas,
        reviewer.reviewer_profile.primary_research_areas,
        reviewer.reviewer_profile.research_area_weights
    )
    
    return (semantic_score * 0.5 + keyword_score * 0.3 + area_score * 0.2)
```

### Performance History (30% weight)
- **Average review quality ratings** from editors
- **Review completion rate** (% of accepted reviews finished)
- **Timeliness score** (average days to complete vs. deadline)
- **Editorial feedback integration**

```python
def calculate_performance_score(reviewer):
    """Calculate reviewer performance score (0.0-1.0)"""
    
    profile = reviewer.reviewer_profile
    
    # Quality score from editor ratings (40%)
    quality_score = profile.average_review_quality / 5.0
    
    # Completion rate (40%)
    completion_rate = profile.reviews_completed / max(profile.reviews_assigned, 1)
    
    # Timeliness (20%) - inverse of average review time
    timeliness_score = min(1.0, 21.0 / profile.average_review_time_days)
    
    return (quality_score * 0.4 + completion_rate * 0.4 + timeliness_score * 0.2)
```

### Availability Factor (20% weight)
- **Current review workload** capacity
- **Historical acceptance rate** for invitations
- **Declared availability status**
- **Geographic timezone considerations**

```python
def calculate_availability_score(reviewer):
    """Calculate reviewer availability score (0.0-1.0)"""
    
    profile = reviewer.reviewer_profile
    
    # Current workload capacity
    current_reviews = ReviewAssignment.objects.filter(
        reviewer=reviewer,
        status__in=['accepted', 'in_progress']
    ).count()
    
    workload_score = max(0.0, 1.0 - (current_reviews / profile.max_concurrent_reviews))
    
    # Historical acceptance rate
    acceptance_rate = profile.invitation_acceptance_rate
    
    # Availability status (boolean to score)
    availability_status = 1.0 if reviewer.is_available else 0.0
    
    return (workload_score * 0.5 + acceptance_rate * 0.3 + availability_status * 0.2)
```

### Conflict Detection (10% penalty)
- **Institutional affiliation conflicts**
- **Recent collaboration detection**
- **Publication co-authorship analysis**
- **Self-citation pattern recognition**

```python
def calculate_conflict_penalty(manuscript, reviewer):
    """Calculate conflict of interest penalty (0.0-1.0, higher = more conflict)"""
    
    penalty = 0.0
    
    # Same institution (major conflict)
    if manuscript.primary_contact.institution == reviewer.institution:
        penalty += 0.8
    
    # Recent collaboration (past 3 years)
    if check_recent_collaboration(manuscript.authors.all(), reviewer):
        penalty += 0.6
    
    # Co-authorship in publication history
    if check_coauthorship_history(manuscript.authors.all(), reviewer):
        penalty += 0.4
    
    # Geographic proximity (same city/region)
    if check_geographic_proximity(manuscript.primary_contact, reviewer):
        penalty += 0.2
    
    return min(1.0, penalty)
```

### Final Scoring Formula

```python
def calculate_reviewer_score(manuscript, reviewer):
    """
    Calculate overall reviewer match score using weighted criteria.
    Returns score (0.0-1.0) and detailed reasoning.
    """
    
    # Calculate individual scores
    expertise_score = calculate_expertise_score(manuscript, reviewer)
    performance_score = calculate_performance_score(reviewer)
    availability_score = calculate_availability_score(reviewer)
    conflict_penalty = calculate_conflict_penalty(manuscript, reviewer)
    
    # Apply weighted formula from PLANNING.md
    final_score = (
        expertise_score * 0.4 +
        performance_score * 0.3 + 
        availability_score * 0.2 -
        conflict_penalty * 0.1
    )
    
    # Ensure score is between 0.0 and 1.0
    final_score = max(0.0, min(1.0, final_score))
    
    # Generate reasoning
    reasoning = generate_match_reasoning(
        expertise_score, performance_score, 
        availability_score, conflict_penalty, 
        manuscript, reviewer
    )
    
    return final_score, reasoning
```

## Implementation Phases

### Phase 1: Text Analysis Pipeline
1. **Implement manuscript text preprocessing** (title, abstract, keywords)
2. **Integrate Google Natural Language API** for entity recognition
3. **Create semantic vector generation** using pre-trained models
4. **Build keyword extraction and weighting** system

```python
# apps/ai/services/text_analysis.py
class TextAnalysisService:
    def analyze_manuscript(self, manuscript):
        """Extract features from manuscript text."""
        
        # Combine text sources
        full_text = self.combine_text_sources(manuscript)
        
        # Google Natural Language API analysis
        entities = self.extract_entities(full_text)
        keywords = self.extract_keywords(full_text)
        sentiment = self.analyze_sentiment(full_text)
        
        # Generate semantic vector
        semantic_vector = self.generate_semantic_vector(full_text)
        
        return {
            'semantic_vector': semantic_vector,
            'entities': entities,
            'keywords': keywords,
            'sentiment': sentiment,
            'research_areas': self.classify_research_areas(full_text)
        }
```

### Phase 2: Matching Algorithm Core
1. **Develop ReviewerMatchingService** with scoring functions
2. **Implement conflict detection algorithms**
3. **Create ranking and recommendation generation**
4. **Add explanation generation** for match reasoning

```python
# apps/ai/services/reviewer_matching.py
class ReviewerMatchingService:
    def find_best_reviewers(self, manuscript, num_recommendations=10):
        """Find and rank best reviewer matches."""
        
        # Get eligible reviewers
        eligible_reviewers = self.get_eligible_reviewers(manuscript)
        
        # Calculate scores for all eligible reviewers
        scored_reviewers = []
        for reviewer in eligible_reviewers:
            score, reasoning = calculate_reviewer_score(manuscript, reviewer)
            scored_reviewers.append({
                'reviewer': reviewer,
                'score': score,
                'reasoning': reasoning
            })
        
        # Sort by score and return top recommendations
        sorted_reviewers = sorted(
            scored_reviewers, 
            key=lambda x: x['score'], 
            reverse=True
        )
        
        return sorted_reviewers[:num_recommendations]
```

### Phase 3: Machine Learning Enhancement
1. **Set up Vertex AI model training pipeline**
2. **Implement feedback loop** for editor selections
3. **Create A/B testing framework** for algorithm variants
4. **Add performance monitoring and analytics**

```python
# apps/ai/services/model_training.py
class ModelTrainingService:
    def retrain_matching_model(self):
        """Quarterly model retraining with new data."""
        
        # Collect training data from editor feedback
        training_data = self.collect_training_data()
        
        # Train improved model on Vertex AI
        model_version = self.train_on_vertex_ai(training_data)
        
        # Validate performance against test set
        if self.validate_model_performance(model_version):
            self.deploy_model(model_version)
        else:
            self.rollback_to_previous_model()
```

### Phase 4: Integration & Optimization
1. **Integrate with Section Editor workflow**
2. **Add real-time matching updates** via HTMX
3. **Implement batch processing** for multiple manuscripts
4. **Create administrative interface** for model management

## Technical Implementation Details

### Semantic Vector Generation
- **Use sentence-transformers** for creating 768-dimensional embeddings
- **Combine title, abstract, and keyword text** for comprehensive representation
- **Store vectors in JSONField** for fast similarity calculations
- **Regular updates** when reviewer publishes new work

```python
from sentence_transformers import SentenceTransformer

class VectorService:
    def __init__(self):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
    
    def generate_semantic_vector(self, text):
        """Generate 768-dimensional semantic vector."""
        # Clean and preprocess text
        cleaned_text = self.preprocess_text(text)
        
        # Generate embedding
        vector = self.model.encode(cleaned_text)
        
        # Convert to list for JSON storage
        return vector.tolist()
```

### Real-time Processing
- **Background tasks via Cloud Tasks** for computationally intensive operations
- **Redis caching** for frequently accessed reviewer profiles
- **Pub/Sub messaging** for workflow updates and notifications
- **Streaming updates to Section Editor interface** via HTMX

### Performance Optimization
- **Pre-computed similarity matrices** for common research areas
- **Batch processing** during off-peak hours
- **Efficient database queries** with strategic indexing
- **Caching of match results** for similar manuscripts

### Continuous Learning
- **Editor feedback integration** to improve future recommendations
- **Quarterly model retraining** with accumulated data
- **Performance tracking** of AI recommendations vs. manual selections
- **Automatic model rollback** if performance degrades

## Database Schema Integration

The AI system leverages existing models with AI-specific fields:

### ReviewerProfile Enhancements
```python
class ReviewerProfile(models.Model):
    # AI matching vectors (already implemented)
    semantic_vector = models.JSONField(default=list)  # 768-dimensional
    keyword_vector = models.JSONField(default=dict)   # TF-IDF weights
    research_area_weights = models.JSONField(default=dict)  # Area strengths
    
    # Performance metrics for AI scoring
    average_review_quality = models.FloatField(default=0.0)
    reviews_completed = models.PositiveIntegerField(default=0)
    average_review_time_days = models.FloatField(default=21.0)
    
    def update_semantic_vector(self, force=False):
        """Update semantic vector from latest publications/expertise."""
        # Implementation for vector updates
        pass
```

### ReviewAssignment AI Integration
```python
class ReviewAssignment(models.Model):
    # AI matching data (already implemented)
    ai_match_score = models.FloatField(
        null=True, blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    ai_match_reasoning = models.TextField(blank=True)
    
    # Track AI recommendation vs. editor selection
    was_ai_recommended = models.BooleanField(default=False)
    ai_recommendation_rank = models.PositiveIntegerField(null=True, blank=True)
```

## User Interface Integration

### Section Editor Dashboard
- **AI Recommendation Panel**: Top 10 recommended reviewers with scores
- **Detailed Match Explanations**: Why each reviewer was recommended
- **Override Capability**: Manual selection with feedback collection
- **Real-time Updates**: Live scoring as reviewer pool changes

### Administrator Interface
- **Model Performance Metrics**: Accuracy, acceptance rates, timing
- **A/B Test Management**: Compare algorithm variants
- **Training Data Review**: Quality assurance for learning data
- **System Configuration**: Adjust scoring weights and parameters

## Expected Outcomes

### Quantitative Metrics
- **90%+ matching accuracy**: Based on editor acceptance rate of AI recommendations
- **50% reduction in reviewer selection time**: Automated shortlist generation
- **85%+ review acceptance rate**: Better initial matching reduces declines
- **15% faster review completion**: Expertise alignment improves efficiency

### Qualitative Improvements
- **Improved review quality**: Better expertise alignment leads to more insightful reviews
- **Balanced workload**: Automatic consideration of reviewer availability and capacity
- **Conflict prevention**: Automated detection of potential conflicts of interest
- **Consistent standards**: Algorithmic matching reduces human bias and variability

## Risk Mitigation

### Technical Risks
- **Algorithm Performance**: Extensive testing, human oversight, fallback to manual selection
- **Data Quality**: Validation pipelines, outlier detection, manual review processes
- **Model Drift**: Performance monitoring, automatic rollback, regular retraining

### Business Risks
- **User Acceptance**: Gradual rollout, explanation interfaces, manual override capability
- **Academic Standards**: Expert advisory validation, peer review of algorithm design
- **Bias Detection**: Fairness metrics, demographic analysis, bias correction algorithms

This comprehensive AI implementation will transform the manual reviewer selection process into an intelligent, data-driven system that maintains human oversight while dramatically improving efficiency and matching quality.