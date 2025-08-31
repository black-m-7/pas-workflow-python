# PAS Manuscript Workflow System - Product Requirements Document

## Project Overview

### Product Name
**PAS (Philippine Agricultural Sciences) Manuscript Workflow System**

### Product Vision
A comprehensive web-based manuscript review management system that automates and streamlines the entire academic publishing workflow from author submission to final publication decision, featuring AI-assisted reviewer matching and role-based workflow management.

### Business Context
Traditional manuscript review processes are manual, paper-based, and prone to delays, miscommunication, and administrative overhead. This system digitalizes the complete workflow for agricultural science journals, reducing processing time while maintaining editorial quality standards.

### Success Metrics
- **Primary**: Reduce average manuscript processing time from 16-20 weeks to 7-12 weeks
- **Secondary**: Achieve >90% user adoption rate within 6 months
- **Tertiary**: Maintain 99.9% system uptime with <2 second response times

---

## User Roles & Personas

### 1. Administrator
**Primary Responsibilities:**
- System oversight and configuration
- User management and role assignments
- Technical support and maintenance
- System monitoring and reporting

**Key Use Cases:**
- Create and manage user accounts
- Configure system settings and deadlines
- Monitor system performance and usage
- Generate reports and analytics
- Manage AI algorithm parameters

**Technical Access Level:** Full system access, database management, configuration changes

### 2. Editor-in-Chief (EIC)
**Primary Responsibilities:**
- Final publication decisions
- Journal quality oversight
- Editorial board management
- Strategic decision making

**Key Use Cases:**
- Review Section Editor recommendations
- Make final accept/reject decisions
- Monitor journal performance metrics
- Manage editorial policies
- Override workflow decisions when necessary

**Unique Privileges:**
- Can view author identities throughout process
- Has final decision authority on all manuscripts
- Can access complete manuscript history
- Can modify workflow timelines

### 3. Section Editor (SE)
**Primary Responsibilities:**
- Manage peer review process for specific research areas
- Assign reviewers using AI recommendations
- Prepare final recommendations for EIC
- Monitor review quality and completion

**Key Use Cases:**
- Evaluate manuscripts for detailed review
- Review AI-generated reviewer recommendations
- Select and assign 2-3 reviewers per manuscript
- Monitor review progress and send reminders
- Consolidate reviews and prepare recommendations
- Manage reviewer pool in their expertise area

**AI Integration:**
- Receives ranked list of reviewer recommendations
- Can accept/reject AI suggestions
- Provides feedback to improve AI accuracy
- Access to reviewer performance metrics

### 4. Journal Editor (JE)
**Primary Responsibilities:**
- Initial manuscript assessment
- Scope and quality evaluation
- Ethics compliance verification
- Assignment to appropriate Section Editors

**Key Use Cases:**
- Conduct initial manuscript screening (Day 1-4)
- Assess manuscript scope fit for journal
- Verify ethics compliance and documentation
- Assign manuscripts to appropriate Section Editors
- Reject manuscripts that don't meet basic criteria

**Assessment Timeline:**
- **Day 1:** Scope assessment (in/out of scope)
- **Days 2-4:** Detailed evaluation (quality, ethics, significance)
- **Outcomes:** Accept to review, Request resubmission, Reject

### 5. External Reviewer
**Primary Responsibilities:**
- Conduct peer review of manuscripts
- Provide detailed feedback and recommendations
- Maintain confidentiality and avoid conflicts of interest

**Key Use Cases:**
- Respond to review invitations (7-day deadline)
- Download and review manuscript materials
- Complete structured review forms
- Submit reviews within deadline (3 weeks + extensions)
- Update availability status and expertise profile

**Review Process:**
- Invitation response: Accept/Decline/Suggest alternative
- Review submission: Structured form + optional file uploads
- Post-review: Receive completion certificate

### 6. Author
**Primary Responsibilities:**
- Submit manuscripts for publication
- Respond to reviewer comments
- Maintain manuscript quality and compliance

**Key Use Cases:**
- Create account and submit new manuscripts
- Manage co-author information and permissions
- Upload manuscript files and supplementary materials
- Track submission status and timeline
- Respond to review comments and resubmit
- Receive final publication decisions

**Submission Requirements:**
- Multi-author support with primary contact designation
- File upload (PDF + supplementary materials)
- Metadata: title, abstract, keywords, research areas
- Ethics documentation (when required)

---

## Detailed Workflow Specifications

### Stage 1: Manuscript Submission (Author)
**Duration:** Immediate upon completion
**Process:**
1. Author creates account or logs in
2. Completes manuscript submission form:
   - Title, abstract, keywords
   - Research area classification
   - Author information (supports multiple authors)
   - Primary contact designation
   - Ethics declarations
3. Uploads manuscript PDF and supplementary files
4. Reviews and confirms submission
5. Receives submission confirmation email with tracking ID

**Validation Requirements:**
- PDF file validation (max 50MB)
- Required field completion
- Author email verification
- File format compliance

**System Actions:**
- Generate unique tracking ID
- Send confirmation emails to all authors
- Create manuscript record in database
- Initiate workflow progression

### Stage 2: Journal Editor Assessment (Days 1-4)
**Duration:** 4 days maximum
**Responsible Role:** Journal Editor

**Day 1 - Scope Assessment:**
- Evaluate manuscript fit with journal scope
- Basic quality and significance check
- Immediate rejection of obviously unsuitable manuscripts

**Days 2-4 - Detailed Evaluation:**
- Methodology quality assessment
- Novelty and significance evaluation
- Ethics compliance verification
- Plagiarism check (if available)
- Statistical analysis review

**Possible Outcomes:**
- **Accept for Review:** Forward to Section Editor
- **Request Resubmission:** Return to author with specific requirements
- **Reject:** Manuscript does not meet journal standards

**Assessment Form Fields:**
- Scope fit rating (1-5 scale)
- Quality assessment scores
- Ethics compliance checklist
- Decision rationale (required text)
- Recommendation priority level

### Stage 3: Section Editor Evaluation (2 weeks)
**Duration:** 14 days maximum
**Responsible Role:** Section Editor

**Process:**
1. SE receives manuscript assignment from JE
2. Conducts detailed evaluation in expertise area
3. Determines if manuscript warrants external review
4. Assigns priority level for reviewer matching

**Evaluation Criteria:**
- Technical accuracy and methodology
- Contribution to field knowledge
- Data quality and statistical analysis
- Literature review completeness
- Writing quality and clarity

**Possible Outcomes:**
- **Proceed to Review:** Assign external reviewers
- **Request Revision:** Return to author with specific requirements
- **Reject:** Manuscript doesn't meet standards for peer review

### Stage 4: AI-Assisted Reviewer Assignment
**Duration:** Ongoing until reviewers assigned
**Responsible Role:** Section Editor with AI assistance

**AI Matching Process:**
1. System analyzes manuscript keywords and content
2. Matches against reviewer expertise profiles
3. Considers reviewer availability and workload
4. Factors in performance history and response rates
5. Generates ranked recommendation list with confidence scores

**Reviewer Selection Interface:**
- Top 10-15 recommended reviewers displayed
- Each recommendation shows:
  - Reviewer name and institution
  - Expertise match percentage
  - Recent review history
  - Current workload status
  - Average response time
- SE can accept AI suggestions or manually search
- Typically assign 2-3 reviewers per manuscript

**AI Algorithm Factors:**
- Keyword matching (manuscript vs reviewer profile)
- Research area alignment
- Recent publication relevance
- Reviewer availability and workload
- Historical performance metrics
- Geographic diversity (when appropriate)

### Stage 5: External Review Process (3 weeks + extensions)
**Duration:** 21 days standard, up to 7-day extensions
**Responsible Role:** External Reviewers

**Invitation Process:**
- Reviewers receive email invitation with manuscript abstract
- 7-day deadline to accept/decline invitation
- Can suggest alternative reviewers if declining
- Conflict of interest declaration required

**Review Process:**
- Access manuscript files through secure portal
- Complete structured review form:
  - Overall recommendation (Accept/Minor Revisions/Major Revisions/Reject)
  - Detailed comments for authors
  - Confidential comments for editors
  - Specific scoring in multiple categories
- Optional: Upload annotated manuscript or additional files

**Review Form Sections:**
1. **Technical Quality:** Methodology, data analysis, statistical approach
2. **Scientific Contribution:** Novelty, significance, impact potential
3. **Presentation:** Writing quality, organization, figures/tables
4. **Literature Review:** Completeness, relevance, citations
5. **Ethics & Methodology:** Compliance, reproducibility
6. **Overall Recommendation:** With detailed justification

**Reminder System:**
- Week 1: Gentle reminder if no progress
- Week 2: More urgent reminder with deadline emphasis
- Week 3: Final reminder with extension offer
- Post-deadline: Escalation to Section Editor

### Stage 6: Review Consolidation
**Duration:** 1 week after all reviews received
**Responsible Role:** Section Editor

**Process:**
1. Analyze all reviewer recommendations
2. Create consolidated review matrix
3. Prepare recommendation summary for EIC
4. Generate author feedback package
5. Create completion certificates for reviewers

**Consolidation Outcomes:**
- **Accept:** Manuscript meets publication standards
- **Minor Revisions:** Small changes required before acceptance
- **Major Revisions:** Significant revisions needed, will require re-review
- **Reject:** Manuscript doesn't meet publication standards

### Stage 7: Author Revision (if required)
**Duration:** 30-60 days depending on revision scope
**Responsible Role:** Authors

**Minor Revisions Process:**
- Authors receive reviewer comments
- Submit revised manuscript with response letter
- No additional external review required
- Direct to EIC for final decision

**Major Revisions Process:**
- Authors receive detailed revision requirements
- Longer timeline for substantial changes
- Revised manuscript returns to same reviewers
- Additional review cycle may be required

**Revision Requirements:**
- Point-by-point response to reviewer comments
- Revised manuscript with changes highlighted
- Updated supplementary materials if needed
- Declaration of changes made

### Stage 8: Final Decision (EIC)
**Duration:** 5 days maximum
**Responsible Role:** Editor-in-Chief

**Process:**
1. Review Section Editor recommendation
2. Examine complete review package
3. Consider journal priorities and space constraints
4. Make final accept/reject decision
5. Communicate decision to author

**Decision Factors:**
- Section Editor recommendation strength
- Reviewer consensus level
- Journal strategic priorities
- Publication space availability
- Overall manuscript quality

**Final Outcomes:**
- **Accept for Publication:** Manuscript approved for publication
- **Reject:** Manuscript not suitable for publication
- **Request Additional Review:** Rare cases requiring more input

---

## Technical Architecture Specifications

### Technology Stack
**Backend Framework:** Django 5.0+ with Python 3.11+
**Database:** PostgreSQL 14+ (Google Cloud SQL)
**Caching:** Redis (Google Cloud Memorystore)
**File Storage:** Google Cloud Storage
**Email Service:** Postmark for transactional emails
**Background Tasks:** Google Cloud Tasks
**Frontend:** HTMX + Tailwind CSS (server-side rendering)
**Deployment:** Google Cloud Run with Docker containers
**Monitoring:** Google Cloud Monitoring + Sentry

### System Requirements

#### Performance Requirements
- **Response Time:** <2 seconds for standard operations
- **File Upload:** Support up to 50MB PDF files
- **Concurrent Users:** 500+ simultaneous users
- **Uptime:** 99.9% availability target
- **Database Performance:** <100ms for standard queries

#### Security Requirements
- **Authentication:** Role-based access control with MFA support
- **Data Encryption:** TLS 1.3 in transit, AES-256 at rest
- **File Security:** Signed URLs for secure file access
- **Audit Logging:** Complete trail of all user actions
- **Privacy:** Anonymous review process (author identity hidden from reviewers)

#### Scalability Requirements
- **Horizontal Scaling:** Auto-scaling Cloud Run instances
- **Database Scaling:** Read replicas for performance
- **File Storage:** Unlimited storage with lifecycle management
- **Caching:** Multi-layer caching strategy for performance

### Database Schema Overview

#### User Management
```sql
-- Custom User model with role-based permissions
Users (id, email, first_name, last_name, role, institution, expertise_keywords, is_active, created_at)
UserProfiles (user_id, orcid_id, bio, availability_status, notification_preferences)
UserSessions (user_id, session_key, created_at, expires_at)
```

#### Manuscript Management
```sql
Manuscripts (id, tracking_id, title, abstract, keywords, research_areas, status, submission_date, primary_contact_id)
ManuscriptAuthors (manuscript_id, user_id, author_name, author_email, author_order, is_corresponding)
ManuscriptFiles (manuscript_id, file_type, file_path, file_size, upload_date, version)
```

#### Workflow Management
```sql
WorkflowSteps (id, manuscript_id, step_type, assigned_to_id, status, started_at, completed_at, deadline)
WorkflowTransitions (id, manuscript_id, from_status, to_status, user_id, timestamp, notes)
WorkflowTemplates (step_type, default_duration_days, next_step_type, required_roles)
```

#### Review Management
```sql
ReviewAssignments (id, manuscript_id, reviewer_id, assigned_by_id, status, invited_at, responded_at, due_date)
Reviews (id, assignment_id, recommendation, technical_quality_score, scientific_contribution_score, overall_comments, confidential_comments)
ReviewerProfiles (user_id, expertise_areas, availability_status, performance_rating, last_review_date)
```

#### AI Matching System
```sql
ReviewerMatches (manuscript_id, reviewer_id, match_score, algorithm_version, factors_json, created_at)
MatchingFeedback (match_id, section_editor_id, was_selected, feedback_rating, improvement_notes)
AlgorithmMetrics (version, accuracy_rate, precision_score, recall_score, last_trained_at)
```

### API Specifications

#### Authentication Endpoints
```
POST /api/auth/login/          # User login
POST /api/auth/logout/         # User logout
POST /api/auth/register/       # User registration
POST /api/auth/password-reset/ # Password reset request
```

#### Manuscript Endpoints
```
GET  /api/manuscripts/              # List manuscripts (filtered by user role)
POST /api/manuscripts/              # Create new manuscript
GET  /api/manuscripts/{id}/         # Retrieve manuscript details
PUT  /api/manuscripts/{id}/         # Update manuscript
GET  /api/manuscripts/{id}/status/  # Get manuscript status
POST /api/manuscripts/{id}/files/   # Upload manuscript files
```

#### Workflow Endpoints
```
GET  /api/workflow/steps/{manuscript_id}/     # Get workflow steps
POST /api/workflow/advance/{manuscript_id}/   # Advance workflow
POST /api/workflow/assign/{step_id}/          # Assign step to user
PUT  /api/workflow/complete/{step_id}/        # Complete workflow step
```

#### Review Endpoints
```
GET  /api/reviews/assignments/           # Get reviewer assignments
POST /api/reviews/{assignment_id}/       # Submit review
GET  /api/reviews/{assignment_id}/       # Get review details
POST /api/reviews/invite/{manuscript_id}/ # Invite reviewers
```

#### AI Matching Endpoints
```
POST /api/ai/match-reviewers/            # Get reviewer recommendations
POST /api/ai/feedback/{match_id}/        # Provide feedback on AI match
GET  /api/ai/metrics/                    # Get AI performance metrics
```

### Email Templates Specifications

#### Template Categories
1. **Account Management:** Registration, password reset, profile updates
2. **Submission Process:** Confirmation, status updates, decision notifications
3. **Review Process:** Invitations, reminders, completion confirmations
4. **Workflow Notifications:** Assignment notifications, deadline reminders
5. **Administrative:** System maintenance, policy updates

#### Key Email Templates

**Submission Confirmation:**
```
Subject: Manuscript Submission Confirmed - {{manuscript.tracking_id}}
Content: Confirmation details, tracking information, expected timeline
Recipients: All authors
Trigger: Immediate upon submission
```

**Review Invitation:**
```
Subject: Review Invitation - {{manuscript.title|truncate:50}}
Content: Manuscript abstract, review deadline, accept/decline links
Recipients: Selected reviewers
Trigger: When SE assigns reviewers
```

**Deadline Reminder:**
```
Subject: Reminder: {{task_type}} Due in {{days_remaining}} Days
Content: Task details, deadline, direct action links
Recipients: Assigned user
Trigger: Based on deadline proximity (70%, 90%, 100%+ of time passed)
```

**Status Update:**
```
Subject: Status Update - {{manuscript.tracking_id}}
Content: Current status, next steps, estimated timeline
Recipients: All authors
Trigger: On workflow status changes
```

### File Management Specifications

#### Supported File Types
- **Primary Manuscript:** PDF (required, max 50MB)
- **Supplementary Materials:** PDF, DOC, DOCX, XLS, XLSX, images (max 25MB each)
- **Review Files:** PDF annotations, reviewer comments (max 10MB each)

#### File Storage Structure
```
gs://pas-manuscripts-{env}/
├── manuscripts/
│   └── {year}/
│       └── {manuscript_id}/
│           ├── original.pdf
│           ├── revision_v1.pdf
│           └── supplementary/
├── reviews/
│   └── {review_id}/
│       ├── comments.pdf
│       └── annotated_manuscript.pdf
└── certificates/
    └── {reviewer_id}/
        └── {year}/
```

#### File Security
- **Access Control:** Signed URLs with expiration
- **Virus Scanning:** Automatic scanning on upload
- **Encryption:** Files encrypted at rest with Google Cloud KMS
- **Audit Logging:** All file access logged
- **Retention Policy:** Files retained for 7 years, then archived

### AI Reviewer Matching Algorithm

#### Input Data
1. **Manuscript Analysis:**
   - Title and abstract keyword extraction
   - Research area classification
   - Methodology identification
   - Citation analysis (if available)

2. **Reviewer Profiles:**
   - Expertise keywords and research areas
   - Publication history and citations
   - Review completion history
   - Current workload and availability

#### Matching Algorithm Logic
```python
def calculate_match_score(manuscript, reviewer):
    """Calculate reviewer match score (0-100)"""
    
    # Keyword similarity (40% weight)
    keyword_score = cosine_similarity(manuscript.keywords, reviewer.expertise)
    
    # Research area alignment (30% weight)
    area_score = research_area_overlap(manuscript.areas, reviewer.areas)
    
    # Reviewer performance (20% weight)
    performance_score = reviewer.avg_rating * reviewer.completion_rate
    
    # Availability factor (10% weight)
    availability_score = calculate_availability(reviewer.current_workload)
    
    total_score = (
        keyword_score * 0.4 +
        area_score * 0.3 +
        performance_score * 0.2 +
        availability_score * 0.1
    )
    
    return min(100, total_score * 100)
```

#### Algorithm Improvement
- **Feedback Loop:** Section editors rate AI recommendations
- **Learning Updates:** Algorithm retraining based on feedback
- **Performance Metrics:** Track accuracy, precision, and recall
- **A/B Testing:** Test algorithm variations for improvement

---

## User Experience Specifications

### Dashboard Requirements by Role

#### Author Dashboard
**Primary Sections:**
- **Overview Cards:** Active submissions (count), under review (count), published (count), drafts (count)
- **Active Submissions:** List with status, progress bars, next deadlines, action buttons
- **Recent Activity:** Timeline of status changes, notifications, deadlines
- **Quick Actions:** New submission, track manuscript, update profile

**Submission Tracking:**
- Visual progress indicator showing current stage
- Estimated completion timeline
- Next action required (if any)
- Complete status history

#### Journal Editor Dashboard
**Primary Sections:**
- **Assessment Queue:** Manuscripts pending assessment, sorted by deadline
- **Performance Metrics:** Average assessment time, completion rate, workload
- **Recent Decisions:** History of assessments with outcomes
- **Workload Management:** Current assignments, capacity indicators

**Assessment Interface:**
- Multi-step assessment form with validation
- Manuscript preview and download
- Decision rationale requirement
- Bulk actions for similar manuscripts

#### Section Editor Dashboard
**Primary Sections:**
- **Active Manuscripts:** Current assignments with status and deadlines
- **AI Recommendations:** Reviewer suggestions with acceptance interface
- **Review Management:** Progress tracking, reminder controls
- **Section Performance:** Metrics for assigned research area

**AI Integration Interface:**
- Ranked reviewer recommendations with match percentages
- Reviewer profile summaries and performance history
- One-click acceptance or manual override options
- Feedback mechanism for AI improvement

#### External Reviewer Dashboard
**Primary Sections:**
- **Invitations:** Pending review invitations with accept/decline
- **Active Reviews:** Current assignments with progress and deadlines
- **Completed Reviews:** History with certificates and ratings
- **Profile Management:** Expertise areas, availability status

**Review Interface:**
- Structured review form with required and optional sections
- File upload for additional comments
- Progress saving and draft functionality
- Clear submission confirmation

#### Editor-in-Chief Dashboard
**Primary Sections:**
- **Decision Queue:** SE recommendations pending final decision
- **Pipeline Overview:** Manuscript counts at each workflow stage
- **Journal Analytics:** Processing times, acceptance rates, quality metrics
- **Editorial Board:** Performance metrics for all editor roles

**Decision Interface:**
- Complete review package display
- SE recommendation with supporting evidence
- Final decision form with rationale requirement
- Bulk decision processing for efficient workflow

#### Administrator Dashboard
**Primary Sections:**
- **System Health:** Uptime, performance metrics, error rates
- **User Management:** Account creation, role assignments, bulk operations
- **Workflow Monitoring:** Stage completion rates, bottleneck identification
- **System Configuration:** Settings management, email templates

### Responsive Design Requirements

#### Desktop (Primary Focus)
- **Resolution:** Optimized for 1920x1080 and 1366x768
- **Browser Support:** Chrome 90+, Firefox 88+, Safari 14+, Edge 90+
- **Layout:** Multi-column layouts with sidebars
- **Forms:** Multi-step forms with inline validation

#### Tablet (Secondary)
- **Resolution:** 768px-1024px width
- **Layout:** Responsive grid with collapsible sidebars
- **Touch Optimization:** Larger buttons and touch targets
- **Forms:** Simplified multi-step progression

#### Mobile (Basic Support)
- **Resolution:** 320px-767px width
- **Layout:** Single column with hamburger navigation
- **Functionality:** Core features accessible, advanced features simplified
- **Performance:** Optimized for slower connections

### Accessibility Requirements

#### WCAG 2.1 AA Compliance
- **Keyboard Navigation:** Full functionality without mouse
- **Screen Readers:** ARIA labels and semantic HTML
- **Color Contrast:** Minimum 4.5:1 ratio for normal text
- **Focus Indicators:** Clear visual focus states
- **Alternative Text:** Descriptive alt text for images

#### Usability Features
- **Font Scaling:** Support for browser zoom up to 200%
- **High Contrast Mode:** Alternative color scheme
- **Reduced Motion:** Respect prefers-reduced-motion setting
- **Clear Language:** Plain English with minimal jargon

---

## Integration Specifications

### External Service Integrations

#### Postmark Email Service
**Configuration:**
```python
POSTMARK_CONFIG = {
    'api_token': env('POSTMARK_TOKEN'),
    'sender_signature': 'notifications@pas-workflow.edu',
    'track_opens': True,
    'track_links': True,
    'delivery_type': 'live'  # or 'test' for development
}
```

**Features Used:**
- Transactional email delivery
- Template management
- Delivery tracking and analytics
- Bounce and spam complaint handling
- Webhook notifications for email events

#### Google Cloud Services
**Cloud SQL:**
- PostgreSQL 14+ managed database
- Automated backups and point-in-time recovery
- Read replicas for performance scaling
- SSL encryption for data in transit

**Cloud Storage:**
- Secure file storage with lifecycle management
- Signed URLs for controlled access
- Automatic virus scanning
- Integration with Django storage backends

**Cloud Tasks:**
- Background job processing
- Email queue management
- File processing workflows
- Retry logic with exponential backoff

**Memorystore Redis:**
- Session storage and caching
- Real-time data synchronization
- Queue management for background tasks
- Performance optimization

### Authentication Integration

#### Single Sign-On (Future)
- **LDAP/Active Directory:** Integration capability for institutional accounts
- **OAuth 2.0:** Support for Google, Microsoft authentication
- **SAML:** Enterprise SSO integration
- **Multi-Factor Authentication:** Time-based OTP support

### API Integration Capabilities

#### Webhook Support
```python
# Webhook endpoints for external integrations
POST /webhooks/postmark/          # Email delivery notifications
POST /webhooks/storage/           # File processing notifications
POST /webhooks/user-sync/         # User directory synchronization
```

#### Export Capabilities
- **Manuscript Data:** JSON, XML, CSV formats
- **Review Analytics:** Performance reports and metrics
- **User Reports:** Activity and usage analytics
- **Audit Logs:** Complete action history export

---

## Security & Compliance Specifications

### Data Protection Requirements

#### Personal Data Handling
- **Data Minimization:** Collect only necessary information
- **Purpose Limitation:** Use data only for stated purposes
- **Consent Management:** Clear opt-in/opt-out mechanisms
- **Data Retention:** Automatic deletion after retention period
- **Right to Erasure:** User account and data deletion capability

#### File Security
- **Upload Security:** Virus scanning and content validation
- **Access Control:** Role-based file access permissions
- **Encryption:** AES-256 encryption for files at rest
- **Secure Transfer:** TLS 1.3 for all data in transit
- **Audit Trail:** Complete file access logging

#### Authentication Security
- **Password Policy:** Minimum 12 characters, complexity requirements
- **Account Lockout:** Protection against brute force attacks
- **Session Management:** Secure session handling with timeout
- **Multi-Factor Authentication:** Optional TOTP/SMS verification
- **Password Recovery:** Secure reset process with email verification

### Compliance Requirements

#### Academic Publishing Standards
- **Peer Review Integrity:** Anonymous review process
- **Conflict of Interest:** Declaration and management system
- **Data Integrity:** Manuscript version control and tracking
- **Editorial Independence:** Clear role separation and permissions
- **Transparency:** Open access to review process timeline

#### Regional Compliance
- **GDPR (EU):** Data protection and privacy rights
- **Data Privacy Act (Philippines):** Local data protection compliance
- **FERPA (US):** Educational records protection (if applicable)
- **Institutional Requirements:** Customizable compliance settings

### Audit & Monitoring

#### Activity Logging
```python
# All user actions logged with:
{
    "user_id": "12345",
    "action": "manuscript_submit",
    "resource_id": "manuscript_67890",
    "ip_address": "192.168.1.1",
    "timestamp": "2024-03-20T14:30:00Z",
    "details": {
        "manuscript_title": "...",
        "files_uploaded": ["manuscript.pdf"],
        "co_authors": ["author2@email.com"]
    }
}
```

#### System Monitoring
- **Performance Metrics:** Response times, error rates, throughput
- **Security Events:** Failed logins, permission violations, suspicious activity
- **System Health:** Database performance, storage usage, memory utilization
- **User Analytics:** Feature usage, workflow completion rates

---

## Testing Requirements

### Test Coverage Requirements

#### Unit Tests (Minimum 90% Coverage)
- **Models:** Data validation, relationships, custom methods
- **Views:** Authentication, permissions, response formats
- **Services:** Business logic, external service integration
- **Forms:** Validation rules, error handling
- **Utilities:** Helper functions, data processing

#### Integration Tests
- **Workflow End-to-End:** Complete manuscript processing cycle
- **Email Integration:** Template rendering and delivery
- **File Management:** Upload, storage, and retrieval
- **Authentication:** Login, permissions, session handling
- **API Endpoints:** Request/response validation

#### Performance Tests
- **Load Testing:** 500+ concurrent users
- **File Upload:** Large file handling (50MB PDFs)
- **Database Performance:** Complex query optimization
- **Caching Effectiveness:** Cache hit/miss ratios

### Test Data Requirements

#### Sample Data Sets
```python
# Test user accounts for each role
SAMPLE_USERS = {
    'admin': {'email': 'admin@test.com', 'role': 'administrator'},
    'eic': {'email': 'eic@test.com', 'role': 'editor_in_chief'},
    'je': {'email': 'je@test.com', 'role': 'journal_editor'},
    'se': {'email': 'se@test.com', 'role': 'section_editor'},
    'reviewer': {'email': 'reviewer@test.com', 'role': 'reviewer'},
    'author': {'email': 'author@test.com', 'role': 'author'}
}

# Sample manuscripts for testing workflows
SAMPLE_MANUSCRIPTS = [
    {
        'title': 'Sustainable Rice Production Methods',
        'research_areas': ['crop_production', 'sustainability'],
        'status': 'submitted'
    },
    {
        'title': 'Soil Microbiome Analysis in Tropical Agriculture',
        'research_areas': ['soil_science', 'microbiology'],
        'status': 'under_review'
    }
]
```

### Testing Strategy
1. **Test-Driven Development:** Write tests before implementation
2. **Continuous Integration:** Automated testing on code changes
3. **Staging Environment:** Production-like testing environment
4. **User Acceptance Testing:** Real user validation before release
5. **Performance Monitoring:** Continuous performance validation

---

## Deployment & Operations

### Environment Strategy

#### Development Environment
- **Local Docker:** Complete local development stack
- **Database:** PostgreSQL container with sample data
- **File Storage:** Local filesystem simulation
- **Email:** Console backend for testing
- **Background Tasks:** Synchronous processing

#### Staging Environment
- **Cloud Infrastructure:** Mirror of production setup
- **Database:** Separate staging database
- **File Storage:** Dedicated staging bucket
- **Email:** Postmark sandbox mode
- **Background Tasks:** Google Cloud Tasks

#### Production Environment
- **High Availability:** Multi-zone deployment
- **Auto Scaling:** Based on CPU and request volume
- **Database:** Production PostgreSQL with backups
- **File Storage:** Production bucket with lifecycle policies
- **Email:** Production Postmark server
- **Monitoring:** Full observability stack

### Operational Requirements

#### Backup Strategy
- **Database:** Daily automated backups with 30-day retention
- **Files:** Cross-region replication and versioning
- **Configuration:** Infrastructure as code with version control
- **Recovery Time Objective:** 4 hours maximum downtime
- **Recovery Point Objective:** Maximum 1 hour data loss

#### Monitoring & Alerting
```yaml
# Key metrics to monitor
- name: "Response Time"
  threshold: "> 2 seconds"
  severity: "warning"

- name: "Error Rate"
  threshold: "> 5%"
  severity: "critical"

- name: "Database Connections"
  threshold: "> 80% of max"
  severity: "warning"

- name: "File Storage Usage"
  threshold: "> 85% of quota"
  severity: "warning"
```

#### Scaling Strategy
- **Horizontal Scaling:** Add Cloud Run instances based on load
- **Database Scaling:** Read replicas for query performance
- **File Storage:** Unlimited scaling with lifecycle management
- **Cache Scaling:** Redis cluster for high availability

---

## Success Criteria & Acceptance Testing

### Functional Requirements Validation

#### Core Workflow Testing
- [ ] Authors can successfully submit manuscripts with multiple authors
- [ ] Journal Editors can assess manuscripts within 4-day deadline
- [ ] Section Editors can assign reviewers using AI recommendations
- [ ] External Reviewers can complete reviews within 3-week deadline
- [ ] Editor-in-Chief can make final publication decisions
- [ ] System automatically progresses workflow based on decisions

#### AI System Validation
- [ ] AI generates relevant reviewer recommendations with >80% SE acceptance rate
- [ ] Algorithm improves accuracy based on SE feedback
- [ ] System handles reviewer unavailability and suggests alternatives
- [ ] Performance metrics track algorithm effectiveness over time

#### Communication System Testing
- [ ] Email notifications sent to appropriate recipients at correct times
- [ ] Reminder system escalates appropriately based on deadlines
- [ ] Users receive timely status updates on workflow progression
- [ ] Email delivery rates maintain >95% success rate

### Performance Requirements Validation
- [ ] Page load times consistently under 2 seconds
- [ ] File uploads support 50MB PDFs without timeout
- [ ] System handles 500+ concurrent users without degradation
- [ ] Database queries execute in under 100ms for standard operations
- [ ] Cache hit rates exceed 80% for frequently accessed data
- [ ] System maintains 99.9% uptime during business hours

### Security Requirements Validation
- [ ] Role-based access control prevents unauthorized actions
- [ ] File access requires proper authentication and permissions
- [ ] All data encrypted in transit using TLS 1.3
- [ ] Sensitive data encrypted at rest using AES-256
- [ ] Audit logs capture all user actions with complete traceability
- [ ] Password policies enforced with complexity requirements

### User Experience Validation
- [ ] All user roles can navigate efficiently to required functions
- [ ] Forms provide clear validation feedback and error messages
- [ ] Mobile interface provides core functionality on smaller screens
- [ ] Accessibility features support screen readers and keyboard navigation
- [ ] User onboarding process is intuitive and well-documented
- [ ] Help documentation covers all major user workflows

---

## Development Guidelines for Claude Code

### Code Quality Standards

#### Django Best Practices
```python
# Model example following Django conventions
class Manuscript(models.Model):
    """
    Represents a manuscript submission in the workflow system.
    
    Attributes:
        tracking_id: Unique identifier for manuscript tracking
        title: Full manuscript title
        abstract: Research abstract/summary
        status: Current workflow status
        submission_date: Date of initial submission
        primary_contact: Main author contact for communications
    """
    
    class StatusChoices(models.TextChoices):
        SUBMITTED = 'submitted', 'Submitted'
        JE_ASSESSMENT = 'je_assessment', 'Journal Editor Assessment'
        SE_EVALUATION = 'se_evaluation', 'Section Editor Evaluation'
        REVIEWER_ASSIGNMENT = 'reviewer_assignment', 'Reviewer Assignment'
        EXTERNAL_REVIEW = 'external_review', 'External Review'
        AUTHOR_REVISION = 'author_revision', 'Author Revision'
        FINAL_DECISION = 'final_decision', 'Final Decision'
        PUBLISHED = 'published', 'Published'
        REJECTED = 'rejected', 'Rejected'
    
    tracking_id = models.CharField(max_length=20, unique=True, db_index=True)
    title = models.CharField(max_length=500)
    abstract = models.TextField()
    keywords = models.TextField(help_text="Comma-separated keywords")
    research_areas = models.JSONField(default=list)
    status = models.CharField(
        max_length=20, 
        choices=StatusChoices.choices, 
        default=StatusChoices.SUBMITTED,
        db_index=True
    )
    submission_date = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    primary_contact = models.ForeignKey(
        'users.User', 
        on_delete=models.CASCADE, 
        related_name='primary_manuscripts'
    )
    
    class Meta:
        ordering = ['-submission_date']
        indexes = [
            models.Index(fields=['status', 'submission_date']),
            models.Index(fields=['tracking_id']),
        ]
    
    def __str__(self):
        return f"{self.tracking_id}: {self.title[:50]}..."
    
    def get_absolute_url(self):
        return reverse('manuscripts:detail', kwargs={'pk': self.pk})
    
    def get_current_workflow_step(self):
        """Get the current active workflow step for this manuscript."""
        return self.workflow_steps.filter(
            status='active'
        ).first()
    
    def calculate_progress_percentage(self):
        """Calculate workflow completion percentage."""
        total_steps = len(self.StatusChoices.choices)
        current_step_index = list(self.StatusChoices.values).index(self.status)
        return int((current_step_index / total_steps) * 100)
```

#### Service Layer Pattern
```python
# services.py example for business logic separation
class ManuscriptService:
    """Business logic for manuscript operations."""
    
    @staticmethod
    def create_manuscript(user, manuscript_data, authors_data, files):
        """
        Create a new manuscript with authors and files.
        
        Args:
            user: Primary contact user
            manuscript_data: Dict with manuscript information
            authors_data: List of author information
            files: Uploaded files
            
        Returns:
            Manuscript: Created manuscript instance
            
        Raises:
            ValidationError: If data validation fails
            FileUploadError: If file processing fails
        """
        with transaction.atomic():
            # Create manuscript
            manuscript = Manuscript.objects.create(
                primary_contact=user,
                tracking_id=generate_tracking_id(),
                **manuscript_data
            )
            
            # Create author relationships
            for order, author_data in enumerate(authors_data, 1):
                ManuscriptAuthor.objects.create(
                    manuscript=manuscript,
                    order=order,
                    **author_data
                )
            
            # Process file uploads
            for file in files:
                FileService.store_manuscript_file(manuscript, file)
            
            # Initialize workflow
            WorkflowService.initiate_workflow(manuscript)
            
            # Send notifications
            NotificationService.send_submission_confirmation(manuscript)
            
            return manuscript
```

#### View Implementation Guidelines
```python
# views.py example with proper error handling and permissions
class ManuscriptSubmissionView(LoginRequiredMixin, CreateView):
    """Handle manuscript submission with multi-step process."""
    
    model = Manuscript
    form_class = ManuscriptSubmissionForm
    template_name = 'manuscripts/submit.html'
    
    def dispatch(self, request, *args, **kwargs):
        """Ensure user has author permissions."""
        if not request.user.has_perm('manuscripts.add_manuscript'):
            raise PermissionDenied("Author role required for submission")
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        """Process valid form submission."""
        try:
            manuscript = ManuscriptService.create_manuscript(
                user=self.request.user,
                manuscript_data=form.cleaned_data,
                authors_data=self.get_authors_data(),
                files=self.request.FILES.getlist('files')
            )
            
            messages.success(
                self.request, 
                f"Manuscript {manuscript.tracking_id} submitted successfully!"
            )
            return redirect('manuscripts:submission_success', pk=manuscript.pk)
            
        except ValidationError as e:
            form.add_error(None, str(e))
            return self.form_invalid(form)
        except FileUploadError as e:
            messages.error(self.request, f"File upload failed: {e}")
            return self.form_invalid(form)
```

### Testing Guidelines

#### Comprehensive Test Coverage
```python
# tests.py example with fixtures and edge cases
class ManuscriptServiceTest(TestCase):
    """Test manuscript business logic."""
    
    def setUp(self):
        """Set up test data."""
        self.user = UserFactory(role='author')
        self.manuscript_data = {
            'title': 'Test Manuscript',
            'abstract': 'Test abstract content',
            'keywords': 'test, manuscript, agriculture',
            'research_areas': ['crop_production']
        }
        self.authors_data = [
            {'name': 'John Doe', 'email': 'john@test.com'},
            {'name': 'Jane Smith', 'email': 'jane@test.com'}
        ]
    
    def test_create_manuscript_success(self):
        """Test successful manuscript creation."""
        manuscript = ManuscriptService.create_manuscript(
            user=self.user,
            manuscript_data=self.manuscript_data,
            authors_data=self.authors_data,
            files=[]
        )
        
        self.assertIsNotNone(manuscript.tracking_id)
        self.assertEqual(manuscript.title, 'Test Manuscript')
        self.assertEqual(manuscript.authors.count(), 2)
        self.assertEqual(manuscript.status, 'submitted')
        
        # Verify workflow initiated
        self.assertTrue(
            manuscript.workflow_steps.filter(
                step_type='je_assessment'
            ).exists()
        )
    
    def test_create_manuscript_invalid_data(self):
        """Test manuscript creation with invalid data."""
        invalid_data = self.manuscript_data.copy()
        invalid_data['title'] = ''  # Empty title
        
        with self.assertRaises(ValidationError):
            ManuscriptService.create_manuscript(
                user=self.user,
                manuscript_data=invalid_data,
                authors_data=self.authors_data,
                files=[]
            )
    
    @patch('manuscripts.services.NotificationService.send_submission_confirmation')
    def test_notification_sent_on_creation(self, mock_notification):
        """Test that notification is sent after manuscript creation."""
        manuscript = ManuscriptService.create_manuscript(
            user=self.user,
            manuscript_data=self.manuscript_data,
            authors_data=self.authors_data,
            files=[]
        )
        
        mock_notification.assert_called_once_with(manuscript)
```

#### Integration Testing
```python
# Integration test example
class WorkflowIntegrationTest(TransactionTestCase):
    """Test complete workflow from submission to decision."""
    
    def test_complete_manuscript_workflow(self):
        """Test full workflow progression."""
        # Author submits manuscript
        author = UserFactory(role='author')
        manuscript = ManuscriptService.create_manuscript(
            user=author,
            manuscript_data=sample_manuscript_data(),
            authors_data=sample_authors_data(),
            files=[]
        )
        
        # Journal Editor assessment
        je = UserFactory(role='journal_editor')
        WorkflowService.assign_to_journal_editor(manuscript, je)
        WorkflowService.complete_je_assessment(
            manuscript, 
            outcome='accept',
            assessor=je
        )
        
        # Section Editor evaluation
        se = UserFactory(role='section_editor')
        WorkflowService.assign_to_section_editor(manuscript, se)
        
        # AI reviewer matching and assignment
        reviewers = ReviewerFactory.create_batch(3)
        matches = AIMatchingService.get_reviewer_recommendations(manuscript)
        selected_reviewers = matches[:2]  # Select top 2
        
        for reviewer_match in selected_reviewers:
            WorkflowService.assign_reviewer(manuscript, reviewer_match.reviewer)
        
        # Complete reviews
        for assignment in manuscript.review_assignments.all():
            ReviewService.submit_review(
                assignment,
                review_data=sample_review_data()
            )
        
        # Section Editor recommendation
        WorkflowService.submit_se_recommendation(
            manuscript,
            recommendation='accept_minor_revisions',
            section_editor=se
        )
        
        # Editor-in-Chief final decision
        eic = UserFactory(role='editor_in_chief')
        WorkflowService.make_final_decision(
            manuscript,
            decision='accept',
            editor_in_chief=eic
        )
        
        # Verify final state
        manuscript.refresh_from_db()
        self.assertEqual(manuscript.status, 'published')
```

### HTMX Implementation Guidelines

#### Dynamic Content Updates
```html
<!-- Template example with HTMX integration -->
<div class="manuscript-list" 
     hx-get="{% url 'manuscripts:list_htmx' %}" 
     hx-trigger="every 30s, load"
     hx-target="this"
     hx-swap="outerHTML">
     
    {% for manuscript in manuscripts %}
    <div class="manuscript-card" 
         hx-get="{% url 'manuscripts:status_update' manuscript.pk %}"
         hx-trigger="status-changed from:body"
         hx-swap="outerHTML">
         
        <div class="manuscript-header">
            <h3>{{ manuscript.title|truncatechars:60 }}</h3>
            <span class="status-badge status-{{ manuscript.status }}">
                {{ manuscript.get_status_display }}
            </span>
        </div>
        
        <div class="progress-bar">
            <div class="progress-fill" 
                 style="width: {{ manuscript.calculate_progress_percentage }}%">
            </div>
        </div>
        
        <div class="manuscript-actions">
            {% if manuscript.can_edit %}
            <button hx-get="{% url 'manuscripts:edit' manuscript.pk %}"
                    hx-target="#modal-content"
                    class="btn btn-secondary">
                Edit
            </button>
            {% endif %}
            
            <a href="{% url 'manuscripts:detail' manuscript.pk %}" 
               class="btn btn-primary">
                View Details
            </a>
        </div>
    </div>
    {% endfor %}
</div>
```

#### Form Handling with HTMX
```python
# HTMX view example
def manuscript_quick_edit_htmx(request, pk):
    """HTMX endpoint for quick manuscript editing."""
    manuscript = get_object_or_404(Manuscript, pk=pk)
    
    # Check permissions
    if not manuscript.can_edit_by_user(request.user):
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        form = ManuscriptQuickEditForm(request.POST, instance=manuscript)
        if form.is_valid():
            form.save()
            messages.success(request, 'Manuscript updated successfully!')
            
            # Return updated manuscript card
            return render(request, 'manuscripts/partials/manuscript_card.html', {
                'manuscript': manuscript
            })
        else:
            # Return form with errors
            return render(request, 'manuscripts/partials/quick_edit_form.html', {
                'form': form,
                'manuscript': manuscript
            })
    
    else:
        form = ManuscriptQuickEditForm(instance=manuscript)
        return render(request, 'manuscripts/partials/quick_edit_form.html', {
            'form': form,
            'manuscript': manuscript
        })
```

### File Handling Implementation

#### Secure File Operations
```python
# File service implementation
class FileService:
    """Handle secure file operations."""
    
    @staticmethod
    def store_manuscript_file(manuscript, file, file_type='manuscript'):
        """
        Store manuscript file securely in Google Cloud Storage.
        
        Args:
            manuscript: Manuscript instance
            file: Uploaded file object
            file_type: Type of file (manuscript, supplementary, etc.)
            
        Returns:
            ManuscriptFile: Created file record
            
        Raises:
            FileValidationError: If file validation fails
            StorageError: If file storage fails
        """
        # Validate file
        validation_errors = FileService.validate_file(file, file_type)
        if validation_errors:
            raise FileValidationError(validation_errors)
        
        # Generate secure filename
        filename = FileService.generate_secure_filename(
            manuscript, file.name, file_type
        )
        
        # Store in Google Cloud Storage
        file_path = f"manuscripts/{manuscript.submission_date.year}/{manuscript.tracking_id}/{filename}"
        
        try:
            stored_path = default_storage.save(file_path, file)
            
            # Create file record
            manuscript_file = ManuscriptFile.objects.create(
                manuscript=manuscript,
                file_type=file_type,
                original_name=file.name,
                stored_path=stored_path,
                file_size=file.size,
                content_type=file.content_type
            )
            
            # Log file upload
            logger.info(f"File uploaded: {filename} for manuscript {manuscript.tracking_id}")
            
            return manuscript_file
            
        except Exception as e:
            logger.error(f"File upload failed: {str(e)}")
            raise StorageError(f"Failed to store file: {str(e)}")
    
    @staticmethod
    def validate_file(file, file_type):
        """Validate uploaded file."""
        errors = []
        
        # File size validation
        max_sizes = {
            'manuscript': 50 * 1024 * 1024,  # 50MB
            'supplementary': 25 * 1024 * 1024,  # 25MB
            'review': 10 * 1024 * 1024   # 10MB
        }
        
        if file.size > max_sizes.get(file_type, 10 * 1024 * 1024):
            errors.append(f"File too large. Maximum size: {max_sizes[file_type] // (1024*1024)}MB")
        
        # File type validation
        allowed_types = {
            'manuscript': ['application/pdf'],
            'supplementary': ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
            'review': ['application/pdf', 'text/plain']
        }
        
        if file.content_type not in allowed_types.get(file_type, ['application/pdf']):
            errors.append(f"Invalid file type. Allowed types: {', '.join(allowed_types[file_type])}")
        
        # Virus scanning (placeholder - implement with actual scanner)
        if FileService.contains_virus(file):
            errors.append("File failed security scan")
        
        return errors
    
    @staticmethod
    def get_secure_file_url(manuscript_file, user, expires_in=3600):
        """Generate secure URL for file access."""
        # Check permissions
        if not manuscript_file.manuscript.can_access_file(user):
            raise PermissionError("User does not have permission to access this file")
        
        # Generate signed URL
        blob = default_storage.bucket.blob(manuscript_file.stored_path)
        url = blob.generate_signed_url(
            expiration=timezone.now() + timedelta(seconds=expires_in),
            method='GET'
        )
        
        # Log file access
        FileAccessLog.objects.create(
            file=manuscript_file,
            user=user,
            access_type='download',
            ip_address=get_client_ip(user.request)
        )
        
        return url
```

### Caching Strategy Implementation

#### Multi-Layer Caching
```python
# Caching service implementation
class CacheService:
    """Centralized caching service."""
    
    CACHE_TIMEOUTS = {
        'user_profile': 3600,        # 1 hour
        'manuscript_list': 1800,     # 30 minutes
        'workflow_status': 600,      # 10 minutes
        'reviewer_suggestions': 7200, # 2 hours
        'system_metrics': 300,       # 5 minutes
    }
    
    @classmethod
    def get_or_set_user_manuscripts(cls, user, filter_params=None):
        """Get user manuscripts with caching."""
        cache_key = cls.get_cache_key('user_manuscripts', user.pk, filter_params)
        
        manuscripts = cache.get(cache_key)
        if manuscripts is None:
            # Query database
            queryset = Manuscript.objects.filter(
                authors=user
            ).select_related('primary_contact').prefetch_related(
                'workflow_steps', 'authors'
            )
            
            if filter_params:
                if filter_params.get('status'):
                    queryset = queryset.filter(status=filter_params['status'])
                if filter_params.get('date_from'):
                    queryset = queryset.filter(submission_date__gte=filter_params['date_from'])
            
            manuscripts = list(queryset)
            
            # Cache results
            cache.set(cache_key, manuscripts, cls.CACHE_TIMEOUTS['manuscript_list'])
        
        return manuscripts
    
    @classmethod
    def invalidate_user_cache(cls, user_pk):
        """Invalidate all cache entries for a user."""
        patterns = [
            f'user_manuscripts:{user_pk}:*',
            f'user_profile:{user_pk}',
            f'user_dashboard_stats:{user_pk}'
        ]
        
        for pattern in patterns:
            cache.delete_pattern(pattern)
    
    @classmethod
    def warm_cache_for_user(cls, user):
        """Pre-populate cache for user's common queries."""
        # Cache user's manuscripts
        cls.get_or_set_user_manuscripts(user)
        
        # Cache dashboard statistics
        stats = DashboardService.get_user_stats(user)
        cache_key = cls.get_cache_key('user_dashboard_stats', user.pk)
        cache.set(cache_key, stats, cls.CACHE_TIMEOUTS['user_profile'])
```

### Error Handling and Logging

#### Comprehensive Error Management
```python
# Custom exceptions
class PASException(Exception):
    """Base exception for PAS system."""
    pass

class WorkflowError(PASException):
    """Workflow-related errors."""
    pass

class FileUploadError(PASException):
    """File upload and processing errors."""
    pass

class PermissionError(PASException):
    """Permission and access control errors."""
    pass

# Logging configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'json': {
            'class': 'pythonjsonlogger.jsonlogger.JsonFormatter',
            'format': '%(levelname)s %(asctime)s %(module)s %(process)d %(thread)d %(message)s'
        }
    },
    'handlers': {
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose'
        },
        'file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': 'logs/pas.log',
            'maxBytes': 50 * 1024 * 1024,  # 50MB
            'backupCount': 5,
            'formatter': 'json'
        },
        'cloud_logging': {
            'level': 'INFO',
            'class': 'google.cloud.logging.handlers.CloudLoggingHandler',
            'formatter': 'json'
        }
    },
    'loggers': {
        'pas': {
            'handlers': ['console', 'file', 'cloud_logging'],
            'level': 'INFO',
            'propagate': False,
        },
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        }
    }
}

# Usage in views and services
import logging

logger = logging.getLogger('pas')

def submit_manuscript(request):
    """Example of proper logging in views."""
    try:
        manuscript = ManuscriptService.create_manuscript(
            user=request.user,
            manuscript_data=form.cleaned_data,
            authors_data=authors_data,
            files=request.FILES.getlist('files')
        )
        
        logger.info(
            f"Manuscript submitted successfully",
            extra={
                'user_id': request.user.pk,
                'manuscript_id': manuscript.pk,
                'tracking_id': manuscript.tracking_id,
                'author_count': len(authors_data),
                'file_count': len(request.FILES.getlist('files'))
            }
        )
        
        return redirect('manuscripts:success', pk=manuscript.pk)
        
    except ValidationError as e:
        logger.warning(
            f"Manuscript submission validation failed",
            extra={
                'user_id': request.user.pk,
                'errors': str(e),
                'form_data': form.cleaned_data
            }
        )
        messages.error(request, f"Validation failed: {e}")
        
    except FileUploadError as e:
        logger.error(
            f"File upload failed during manuscript submission",
            extra={
                'user_id': request.user.pk,
                'error': str(e),
                'files': [f.name for f in request.FILES.getlist('files')]
            }
        )
        messages.error(request, f"File upload failed: {e}")
        
    except Exception as e:
        logger.error(
            f"Unexpected error during manuscript submission",
            extra={
                'user_id': request.user.pk,
                'error': str(e),
                'traceback': traceback.format_exc()
            },
            exc_info=True
        )
        messages.error(request, "An unexpected error occurred. Please try again.")
    
    return render(request, 'manuscripts/submit.html', {'form': form})
```

---

## Final Implementation Notes

### Claude Code Integration Points

When implementing with Claude Code, focus on these key integration points:

1. **Model Relationships**: Ensure all foreign key relationships are properly defined with appropriate `related_name` attributes
2. **Service Layer**: Implement business logic in dedicated service classes rather than views or models
3. **Error Handling**: Use custom exceptions and comprehensive logging throughout
4. **Testing**: Write tests for all critical functionality with good coverage
5. **Performance**: Implement caching strategies from the beginning
6. **Security**: Follow Django security best practices and implement proper permissions

### Priority Implementation Order

1. **Week 1-2**: Core models, authentication, and basic infrastructure
2. **Week 3-4**: Email service, file handling, and basic workflow
3. **Week 5-6**: Complete manuscript submission and JE assessment
4. **Week 7-8**: Workflow engine and deadline management
5. **Week 9-10**: User interfaces and HTMX interactions
6. **Week 11-12**: AI reviewer matching and final polish

This PRD provides comprehensive guidance for Claude Code to implement the PAS Manuscript Workflow System according to all specified requirements and best practices.