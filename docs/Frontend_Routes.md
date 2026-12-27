# Saathi HTTP routes

Generated from route declarations. [Screen flows and payloads](Frontend_API.md). Parameters use Python schema names. Click a handler for its implementation.

|Method|Path|Auth|Inputs|Response|Handler|
|---|---|---|---|---|---|
|GET|`/api/v1/ai/capabilities`|utility|—|CapabilitiesResponse|[get_capabilities](../backend/app/ai/routes/intent.py#L31)|
|POST|`/api/v1/ai/fraud/analyze`|utility|req: FraudAnalyzeRequest, x_saathi_approach: str &#124; None = Header(default=None)|FraudAnalyzeResponse|[fraud_analyze](../backend/app/ai/routes/fraud.py#L76)|
|POST|`/api/v1/ai/fraud/complaint/draft`|utility|req: ComplaintDraftRequest, x_saathi_approach: str &#124; None = Header(default=None)|ComplaintDraftResponse|[fraud_complaint_draft](../backend/app/ai/routes/fraud.py#L225)|
|POST|`/api/v1/ai/fraud/complaint/extract`|utility|req: ComplaintExtractRequest, x_saathi_approach: str &#124; None = Header(default=None)|ComplaintExtractResponse|[fraud_complaint_extract](../backend/app/ai/routes/fraud.py#L145)|
|GET|`/api/v1/ai/fraud/emergency-content`|utility|language: str = 'hinglish'|EmergencyContentResponse|[fraud_emergency_content](../backend/app/ai/routes/fraud.py#L60)|
|GET|`/api/v1/ai/fraud/quiz`|utility|language: str = 'hinglish', count: int = 3, scam_type: str &#124; None = None|FraudQuizResponse|[fraud_quiz_get](../backend/app/ai/routes/fraud.py#L266)|
|POST|`/api/v1/ai/fraud/quiz`|utility|req: FraudQuizRequest|FraudQuizResponse|[fraud_quiz_post](../backend/app/ai/routes/fraud.py#L286)|
|POST|`/api/v1/ai/fraud/screenshot`|utility|image: UploadFile = File(...), language: str = Form('auto'), x_saathi_approach: str &#124; None = Header(default=None)|FraudScreenshotResponse|[fraud_screenshot](../backend/app/ai/routes/fraud.py#L83)|
|POST|`/api/v1/ai/insurance/checklist`|utility|req: InsuranceChecklistRequest|InsuranceChecklistResponse|[insurance_checklist](../backend/app/ai/routes/insurance.py#L176)|
|POST|`/api/v1/ai/insurance/intake`|bearer if persisted|req: InsuranceIntakeRequest, x_saathi_approach: str &#124; None = Header(default=None)|InsuranceIntakeResponse|[insurance_intake](../backend/app/ai/routes/insurance.py#L42)|
|POST|`/api/v1/ai/insurance/summary`|utility|req: InsuranceSummaryRequest|InsuranceSummaryResponse|[insurance_summary](../backend/app/ai/routes/insurance.py#L193)|
|POST|`/api/v1/ai/intent/route`|utility|req: IntentRouteRequest, x_saathi_approach: str &#124; None = Header(default=None)|IntentRouteResponse|[route_intent](../backend/app/ai/routes/intent.py#L57)|
|POST|`/api/v1/ai/loan/explain`|utility|req: LoanExplainRequest, x_saathi_approach: str &#124; None = Header(default=None)|LoanExplainResponse|[loan_explain](../backend/app/ai/routes/loan.py#L144)|
|POST|`/api/v1/ai/loan/kfs/extract`|utility|x_saathi_approach: str &#124; None = Header(default=None)|KFSExtractResponse|[loan_kfs_extract](../backend/app/ai/routes/loan.py#L53)|
|POST|`/api/v1/ai/loan/teachback/grade`|utility|req: TeachBackGradeRequest, x_saathi_approach: str &#124; None = Header(default=None)|TeachBackGradeResponse|[loan_teachback_grade](../backend/app/ai/routes/loan.py#L297)|
|POST|`/api/v1/ai/loan/teachback/question`|utility|req: TeachBackQuestionRequest|TeachBackQuestionResponse|[loan_teachback_question](../backend/app/ai/routes/loan.py#L280)|
|POST|`/api/v1/ai/loan/whatif`|utility|req: LoanWhatIfRequest, x_saathi_approach: str &#124; None = Header(default=None)|LoanWhatIfResponse|[loan_whatif](../backend/app/ai/routes/loan.py#L182)|
|POST|`/api/v1/ai/speech/synthesize`|live bearer + consent|req: SpeechSynthesizeRequest, x_allow_paid: bool = Header(False)|SpeechSynthesizeResponse|[speech_synthesize](../backend/app/ai/routes/speech.py#L68)|
|POST|`/api/v1/ai/speech/transcribe`|live bearer + consent|x_allow_paid: bool = Header(False), audio: UploadFile = File(...), language_hint: str = Form('auto'), x_saathi_approach: str &#124; None = Header(default=None)|SpeechTranscribeResponse|[speech_transcribe](../backend/app/ai/routes/speech.py#L19)|
|POST|`/api/v1/ai/twin/impact`|utility|req: TwinImpactRequest|TwinImpactResponse|[twin_impact](../backend/app/ai/routes/twin.py#L13)|
|POST|`/api/v1/ai/verify/question`|utility|req: GenericVerifyQuestionRequest|GenericVerifyQuestionResponse|[verify_question](../backend/app/ai/routes/loan.py#L342)|
|POST|`/api/v1/auth/demo`|public|—|Login|[login](../backend/app/auth.py#L58)|
|POST|`/api/v1/auth/renew`|renew bearer|—|Login|[renew](../backend/app/auth.py#L84)|
|GET|`/api/v1/cases`|demo bearer|—|JSON|[history](../backend/app/workflows.py#L37)|
|GET|`/api/v1/cases/{kind}/{case_id}`|demo bearer|kind: Kind, case_id: str|JSON|[summary](../backend/app/workflows.py#L65)|
|GET|`/api/v1/cases/{kind}/{case_id}/decisions`|demo bearer|kind: str, case_id: str|JSON|[timeline](../backend/app/decisions.py#L41)|
|GET|`/api/v1/claims`|demo bearer|—|list[Claim]|[claims](../backend/app/claim_routes.py#L104)|
|POST|`/api/v1/claims`|demo bearer|body: CreateClaim|Claim|[create_claim](../backend/app/claim_routes.py#L74)|
|POST|`/api/v1/claims/extract`|demo bearer|data: Extraction, x_allow_paid: bool = Header(False)|Conversation|[extract](../backend/app/harness.py#L404)|
|GET|`/api/v1/claims/{claim_id}`|demo bearer|claim_id: str|Claim|[claim](../backend/app/claim_routes.py#L109)|
|PATCH|`/api/v1/claims/{claim_id}`|demo bearer|claim_id: str, body: EditClaim|Claim|[edit_claim](../backend/app/claim_routes.py#L114)|
|GET|`/api/v1/claims/{claim_id}/checklist`|demo bearer|claim_id: str|list[ChecklistItem]|[checklist](../backend/app/claim_routes.py#L120)|
|POST|`/api/v1/claims/{claim_id}/documents`|demo bearer|claim_id: str, body: AttachPlaceholder|Claim|[attach_placeholder](../backend/app/claim_routes.py#L125)|
|DELETE|`/api/v1/claims/{claim_id}/files/{slot}`|demo bearer|claim_id: str, slot: str, revision: int|JSON|[remove](../backend/app/evidence.py#L99)|
|GET|`/api/v1/claims/{claim_id}/files/{slot}`|demo bearer|claim_id: str, slot: str|JSON|[download](../backend/app/evidence.py#L81)|
|PUT|`/api/v1/claims/{claim_id}/files/{slot}`|demo bearer|claim_id: str, slot: str, revision: int|JSON|[upload](../backend/app/evidence.py#L65)|
|GET|`/api/v1/claims/{claim_id}/receipt`|demo bearer|claim_id: str|ClaimReceipt|[receipt](../backend/app/claim_routes.py#L169)|
|GET|`/api/v1/claims/{claim_id}/review`|demo bearer|claim_id: str|ClaimReview|[review](../backend/app/claim_routes.py#L131)|
|GET|`/api/v1/claims/{claim_id}/status`|demo bearer|claim_id: str|ClaimStatus|[status](../backend/app/claim_routes.py#L154)|
|POST|`/api/v1/claims/{claim_id}/submit`|demo bearer|claim_id: str, body: SubmitClaim, idempotency_key: str &#124; None = Header(None)|Claim|[submit](../backend/app/claim_routes.py#L139)|
|GET|`/api/v1/claims/{claim_id}/timeline`|demo bearer|claim_id: str|list[ClaimEvent]|[timeline](../backend/app/claim_routes.py#L164)|
|GET|`/api/v1/coaching/{kind}/{key}`|demo bearer|kind: Literal['loan', 'session', 'ticket'], key: str, style: Literal['plain', 'short', 'step by step'] = 'plain'|JSON|[coaching](../backend/app/coaching.py#L38)|
|POST|`/api/v1/coaching/{kind}/{key}`|demo bearer|kind: Literal['loan', 'session', 'claim', 'ticket'], key: str, body: Assist|JSON|[assist](../backend/app/coaching.py#L140)|
|POST|`/api/v1/demo/advance`|demo bearer|body: AdvanceClaim|Claim|[advance](../backend/app/claim_routes.py#L177)|
|GET|`/api/v1/demo/persona`|public|—|DemoPersonaResponse|[get_demo_persona](../backend/app/main.py#L167)|
|POST|`/api/v1/demo/persona/reset`|public|—|DemoPersonaResponse|[reset_demo](../backend/app/main.py#L179)|
|POST|`/api/v1/demo/reset`|demo bearer|—|dict[str, bool]|[reset](../backend/app/auth.py#L78)|
|GET|`/api/v1/health`|public|—|HealthResponse|[health_check](../backend/app/main.py#L138)|
|GET|`/api/v1/loans`|demo bearer|—|JSON|[history](../backend/app/loans.py#L174)|
|POST|`/api/v1/loans`|demo bearer|body: Start|JSON|[start](../backend/app/loans.py#L159)|
|GET|`/api/v1/loans/{session_id}`|demo bearer|session_id: UUID|JSON|[read](../backend/app/loans.py#L180)|
|POST|`/api/v1/loans/{session_id}`|demo bearer|session_id: UUID, body: Action|JSON|[act](../backend/app/loans.py#L325)|
|GET|`/api/v1/loans/{session_id}/context`|demo bearer|session_id: str|JSON|[get_context](../backend/app/context_tools.py#L138)|
|GET|`/api/v1/loans/{session_id}/summary`|demo bearer|session_id: UUID|JSON|[read](../backend/app/loans.py#L180)|
|GET|`/api/v1/me/context`|demo bearer|—|JSON|[get_profile](../backend/app/context_tools.py#L79)|
|PUT|`/api/v1/me/context`|demo bearer|data: Profile|JSON|[configure](../backend/app/context_tools.py#L73)|
|POST|`/api/v1/me/context/sample`|demo bearer|language: Language = 'en'|JSON|[sample](../backend/app/context_tools.py#L85)|
|GET|`/api/v1/me/dashboard`|demo bearer|—|JSON|[dashboard](../backend/app/context_tools.py#L201)|
|PUT|`/api/v1/me/dashboard/plan`|demo bearer|data: EmiPlan|JSON|[save_plan](../backend/app/context_tools.py#L207)|
|PUT|`/api/v1/me/push/devices`|demo bearer|data: Subscription|JSON|[register](../backend/app/push.py#L45)|
|POST|`/api/v1/me/push/unsubscribe`|demo bearer|data: Device|JSON|[unsubscribe](../backend/app/push.py#L63)|
|GET|`/api/v1/offers`|demo bearer|—|JSON|[offers](../backend/app/loans.py#L88)|
|GET|`/api/v1/offers/{offer_id}`|demo bearer|offer_id: str, version: str &#124; None = None|JSON|[disclosure](../backend/app/loans.py#L93)|
|GET|`/api/v1/policies`|demo bearer|—|list[Policy]|[policies](../backend/app/claim_routes.py#L61)|
|GET|`/api/v1/policies/{policy_id}`|demo bearer|policy_id: str|Policy|[policy](../backend/app/claim_routes.py#L66)|
|POST|`/api/v1/sessions`|demo bearer|—|Conversation|[create](../backend/app/harness.py#L410)|
|GET|`/api/v1/sessions/{session_id}`|demo bearer|session_id: str|Conversation|[read](../backend/app/harness.py#L415)|
|POST|`/api/v1/sessions/{session_id}/messages`|demo bearer|session_id: str, data: Followup, x_allow_paid: bool = Header(False)|Conversation|[send](../backend/app/harness.py#L420)|
|GET|`/api/v1/speech/config`|demo bearer|—|JSON|[config](../backend/app/speech_routes.py#L51)|
|POST|`/api/v1/speech/synthesize`|bearer + live consent|body: SpeechRequest, x_allow_paid: bool = Header(False)|Response|[synthesize](../backend/app/speech_routes.py#L131)|
|POST|`/api/v1/speech/transcribe`|bearer + live consent|file: UploadFile, language: Annotated[Language, Form()] = 'unknown', x_allow_paid: bool = Header(False)|Transcript|[transcribe](../backend/app/speech_routes.py#L79)|
|GET|`/api/v1/tickets`|demo bearer|—|JSON|[tickets](../backend/app/tickets.py#L335)|
|POST|`/api/v1/tickets`|demo bearer|report: Report|JSON|[prepare](../backend/app/tickets.py#L235)|
|GET|`/api/v1/tickets/{ticket_id}`|demo bearer|ticket_id: UUID|JSON|[detail](../backend/app/tickets.py#L258)|
|PATCH|`/api/v1/tickets/{ticket_id}`|demo bearer|ticket_id: UUID, body: Edit|JSON|[edit](../backend/app/tickets.py#L274)|
|POST|`/api/v1/tickets/{ticket_id}`|demo bearer|ticket_id: UUID, action: Action|JSON|[transition](../backend/app/tickets.py#L349)|
|GET|`/api/v1/users/me`|demo bearer|—|Profile|[profile](../backend/app/auth.py#L71)|
|GET|`/health`|public|—|HealthResponse|[health_check](../backend/app/main.py#L138)|
