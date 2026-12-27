# Control index

Source sites grouped by file. Loops count once. Includes wrappers and their implementations. Open the [interactive inventory](inventory.html) for captured arguments, nested text, decoration and CSS. Line numbers refer to this snapshot.



## Flutter · dashboard_shell

[frontend/lib/app/dashboard_shell.dart](../../frontend/lib/app/dashboard_shell.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [151](../../frontend/lib/app/dashboard_shell.dart#L151) | _Shell.build | InkWell | onTap: () => jump(pages[i]) · child: Container( decoration: BoxDecoration( border: Border( bottom: BorderSide( width: 3, color |
| [206](../../frontend/lib/app/dashboard_shell.dart#L206) | _Shell.build | IconButton | tooltip: t(ask) · icon: const Orb(30) · onPressed: () => jump('/speak') |
| [211](../../frontend/lib/app/dashboard_shell.dart#L211) | _Shell.build | PopupMenuButton | tooltip: t('Language&#124;भाषा&#124;भाषा&#124;Language') · onSelected: (v) => ref.read(languageProvider.notifier).setLanguage(v) · initialValue: language · itemBuilder: (_) => [ for (final l in SaathiLanguage.values) PopupMenuItem(value: l, child: Text |
| [217](../../frontend/lib/app/dashboard_shell.dart#L217) | _Shell.build | PopupMenuItem | child: Text(l.nativeLabel) · value: l |
| [238](../../frontend/lib/app/dashboard_shell.dart#L238) | _Shell.build | IconButton | tooltip: t(titles[4]) · icon: Badge( isLabelVisible: ref.watch(caseActivity).isNotEmpty && ref.watch(caseActivity) != se · onPressed: () { setState(() => seen = ref.read(caseActivity)); jump('/history'); } |
| [251](../../frontend/lib/app/dashboard_shell.dart#L251) | _Shell.build | PopupMenuButton | tooltip: t('Profile&#124;प्रोफ़ाइल&#124;प्रोफाइल&#124;Profile') · onSelected: (v) { if (v == 'theme') { final on = !ref.read(nightMode); ref.read(nightMode.notifi · itemBuilder: (_) => [ PopupMenuItem( value: '/profile', child: Text(t('Profile&#124;प्रोफ़ाइल&#124;प्रोफाइ · child: Padding( padding: const EdgeInsets.all(5), child: art('avatar', wide ? 40 : 34), ) |
| [263](../../frontend/lib/app/dashboard_shell.dart#L263) | _Shell.build | PopupMenuItem | child: Text(t('Profile&#124;प्रोफ़ाइल&#124;प्रोफाइल&#124;Profile')) · value: '/profile' |
| [267](../../frontend/lib/app/dashboard_shell.dart#L267) | _Shell.build | PopupMenuItem | child: Text( t( ref.read(nightMode) ? 'Light mode&#124;हल्का रंग&#124;हलका रंग&#124;Light mode' : 'Dark mode&#124;गह · value: 'theme' |
| [277](../../frontend/lib/app/dashboard_shell.dart#L277) | _Shell.build | PopupMenuItem | child: Text(t('Settings&#124;सेटिंग&#124;सेटिंग&#124;Settings')) · value: '/settings' |
| [281](../../frontend/lib/app/dashboard_shell.dart#L281) | _Shell.build | PopupMenuItem | child: Text( t('Emergency help&#124;तुरंत मदद&#124;तातडीची मदत&#124;Emergency help'), ) · value: '/emergency' |
| [310](../../frontend/lib/app/dashboard_shell.dart#L310) | _Shell.build | InkWell | onTap: () => jump('/home') · child: FittedBox( fit: BoxFit.scaleDown, alignment: Alignment.centerLeft, child: Row( children:  |

## Flutter · cases_shell_screen

[frontend/lib/features/cases/cases_shell_screen.dart](../../frontend/lib/features/cases/cases_shell_screen.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [25](../../frontend/lib/features/cases/cases_shell_screen.dart#L25) | CasesShellScreen.build | TextButton.icon | icon:const Icon(Icons.history) · label:Text(tr(context,'Saved cases','सहेजे गए केस','जतन केलेली प्रकरणे')) · onPressed:()=>context.push('/history') |
| [29](../../frontend/lib/features/cases/cases_shell_screen.dart#L29) | CasesShellScreen.build | FilledButton.icon | icon: const Icon(Icons.receipt_long) · label: Text( tr( context, 'My support tickets', 'मेरी शिकायतें', 'माझ्या तक्रारी', ), ) · onPressed: () => context.push('/tickets') |
| [45](../../frontend/lib/features/cases/cases_shell_screen.dart#L45) | CasesShellScreen.build | ErrorStateView | onRetry: () => ref.read(homeDashboardProvider.notifier).refresh() · message: err.toString() |
| [67](../../frontend/lib/features/cases/cases_shell_screen.dart#L67) | CasesShellScreen.build | SaathiCard | onTap: () => context.push( item.moduleType == 'fraud' ? '/tickets' : '/${item.moduleType}', ) · child: Column( crossAxisAlignment: CrossAxisAlignment.start, children: [ Wrap( spacing: AppSpaci |

## Flutter · saved_cases

[frontend/lib/features/cases/saved_cases.dart](../../frontend/lib/features/cases/saved_cases.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [87](../../frontend/lib/features/cases/saved_cases.dart#L87) | _SavedCasesState.build | IconButton | icon: const Icon(Icons.refresh) · onPressed: busy ? null : refresh |
| [96](../../frontend/lib/features/cases/saved_cases.dart#L96) | _SavedCasesState.build | RefreshIndicator | onRefresh: refresh · child: ListView( physics: const AlwaysScrollableScrollPhysics(), padding: const EdgeInsets.all(2 |
| [129](../../frontend/lib/features/cases/saved_cases.dart#L129) | _SavedCasesState.build | ChoiceChip | label: Text( '${key == "all" ? t("All", "सभी", "सर्व") : caseLabel(context, key)} ${items.where( · selected: filter == key · onSelected: (_) => setState(() => filter = key) · showCheckmark: false |
| [152](../../frontend/lib/features/cases/saved_cases.dart#L152) | _SavedCasesState.build | ListTile | title: Text( '${caseLabel(context, item["kind"])} • ${caseLabel(context, item["state"])}', ) · onTap: () async { await context.push(item['route']); if (mounted) await refresh(); } · leading: CircleAvatar( child: Icon(switch (item['kind']) { 'loan' => Icons.account_balance_outli · subtitle: Text( [ if (item['reference'] != null) item['reference'], localTime(item['updated_at'] |

## Flutter · suraksha_shell_screen

[frontend/lib/features/fraud/suraksha_shell_screen.dart](../../frontend/lib/features/fraud/suraksha_shell_screen.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [35](../../frontend/lib/features/fraud/suraksha_shell_screen.dart#L35) | SurakshaShellScreen.build | ListTile | title: Text(entry.value) · onTap: () => context.push(entry.key) · contentPadding: const EdgeInsets.all(16) · leading: switch(entry.key){ '/emergency'=>Icon(Icons.phone,color:Theme.of(context).colorScheme.e |

## Flutter · cash_flow

[frontend/lib/features/home/cash_flow.dart](../../frontend/lib/features/home/cash_flow.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [119](../../frontend/lib/features/home/cash_flow.dart#L119) | _Cash.build | IconButton | tooltip: t( 'Show or hide amounts&#124;रकम दिखाएँ या छिपाएँ&#124;रक्कम दाखवा किंवा लपवा&#124;Rakam dikhao ya ch · icon: Icon( widget.hidden ? Icons.visibility_off_outlined : Icons.visibility_outlined, size: 18, · onPressed: () { setState(() => selected = null); widget.toggle(); } |
| [142](../../frontend/lib/features/home/cash_flow.dart#L142) | _Cash.build | DropdownButton | icon: const Icon(Icons.expand_more, size: 17) · value: n · onChanged: (v) => setState(() { period = v; selected = null; }) · isDense: true |
| [153](../../frontend/lib/features/home/cash_flow.dart#L153) | _Cash.build | DropdownMenuItem | value: d · child: Padding( padding: const EdgeInsets.symmetric(vertical: 2), child: Text( t( 'Last # days&#124;प |
| [256](../../frontend/lib/features/home/cash_flow.dart#L256) | _Cash.build | MouseRegion | onHover: (e) => point(e.localPosition.dx) · onExit: (_) => setState(() => selected = null) · child: GestureDetector( behavior: HitTestBehavior.opaque, onTapDown: (e) => point(e.localPositio |
| [259](../../frontend/lib/features/home/cash_flow.dart#L259) | _Cash.build | GestureDetector | onTapDown: (e) => point(e.localPosition.dx) · onHorizontalDragUpdate: (e) => point(e.localPosition.dx) · behavior: HitTestBehavior.opaque · child: CustomPaint( painter: _Plot( n, c.outlineVariant, i, earnings, expenses, ceiling, ), ) |

## Flutter · dashboard

[frontend/lib/features/home/dashboard.dart](../../frontend/lib/features/home/dashboard.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [209](../../frontend/lib/features/home/dashboard.dart#L209) | _Dashboard.build | InkWell | onTap: () => go('/speak') · customBorder: const StadiumBorder() · child: Padding( padding: const EdgeInsets.fromLTRB(9, 7, 17, 7), child: Row( children: [ Orb(sma |
| [236](../../frontend/lib/features/home/dashboard.dart#L236) | _Dashboard.build | FilledButton.icon | icon: const Icon(Icons.arrow_forward, size: 18) · label: Text( t('Plan my EMI&#124;किस्त की योजना&#124;हप्ता नियोजन&#124;EMI plan'), textAlign: TextAlign.center, · onPressed: edit · style: FilledButton.styleFrom( backgroundColor: Colors.white, foregroundColor: const Color(0xff1 |
| [322](../../frontend/lib/features/home/dashboard.dart#L322) | _Dashboard.build | IconButton.outlined | icon: const Icon( Icons.north_east, size: 18, color: Colors.white, ) · onPressed: () => go('/loan') · style: IconButton.styleFrom( side: const BorderSide(color: Colors.white38), ) |
| [463](../../frontend/lib/features/home/dashboard.dart#L463) | _Dashboard.build | InkWell | onTap: () => go(path) · borderRadius: BorderRadius.circular(17) · child: Padding( padding: EdgeInsets.symmetric( vertical: small ? 8 : 19, horizontal: small ? 2 : |
| [516](../../frontend/lib/features/home/dashboard.dart#L516) | _Dashboard.build | TextButton.icon | icon: Icon(offline ? Icons.refresh : Icons.calendar_month) · label: Text( offline ? t('Retry&#124;फिर कोशिश करें&#124;पुन्हा प्रयत्न करा&#124;Retry') : t( 'Add the last 7 d · onPressed: () async { if (!offline) await context.push('/profile'); if (mounted) await load(); } |
| [541](../../frontend/lib/features/home/dashboard.dart#L541) | _Dashboard.build | RefreshIndicator | onRefresh: load · child: ListView( controller: scroll, physics: const AlwaysScrollableScrollPhysics(), children: [ |
| [606](../../frontend/lib/features/home/dashboard.dart#L606) | _Dashboard.build | TextButton | child: Text( t('View all →&#124;सभी देखें →&#124;सर्व पहा →&#124;Sab dekho →'), ) · onPressed: () => go('/history') |
| [619](../../frontend/lib/features/home/dashboard.dart#L619) | _Dashboard.build | ListTile | title: Text( t( offline ? 'Cases unavailable. Tap to retry.&#124;मामले नहीं मिले। फिर कोशिश करें।&#124;प्र · onTap: load · leading: Icon( offline ? Icons.cloud_off : Icons.folder_open, ) |
| [633](../../frontend/lib/features/home/dashboard.dart#L633) | _Dashboard.build | ListTile | title: Text( caseLabel(context, item['kind']), style: TextStyle( fontWeight: script.weight(FontW · onTap: () => go(item['route']) · contentPadding: EdgeInsets.symmetric( horizontal: small ? 12 : 23, vertical: 7, ) · leading: CircleAvatar( child: Icon( icons[switch (item['kind']) { 'loan' => 1, 'ticket' => 3, _  |

## Flutter · planner

[frontend/lib/features/home/planner.dart](../../frontend/lib/features/home/planner.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [102](../../frontend/lib/features/home/planner.dart#L102) | _Planner.build | ActionChip | label: Text( t( '₹1,200 extra cost&#124;₹१,२०० और खर्च&#124;₹१,२०० जादा खर्च&#124;₹1,200 aur kharcha', ), ) · onPressed: () => setState(() => p[4] = 1200) |
| [114](../../frontend/lib/features/home/planner.dart#L114) | _Planner.build | ActionChip | label: Text( t( '#-day average&#124;# दिन का औसत&#124;# दिवसांची सरासरी&#124;# din ka average', ).replaceAll( ' · onPressed: () => setState(() { p[2] = (total(earnings, n) / n).round(); p[3] = (total(expenses,  |
| [146](../../frontend/lib/features/home/planner.dart#L146) | _Planner.build | Slider | value: p[i].clamp(0, fields[i].$2).toDouble() · onChanged: (v) => setState(() => p[i] = v.round()) · min: 0 · max: fields[i].$2.toDouble() |
| [165](../../frontend/lib/features/home/planner.dart#L165) | _Planner.build | TextButton | child: Text( t( review ? 'Edit&#124;बदलें&#124;बदला&#124;Badlo' : 'Cancel&#124;रद्द करें&#124;रद्द करा&#124;Cancel', ), ) · onPressed: () => review ? setState(() => review = false) : Navigator.pop(context) |
| [178](../../frontend/lib/features/home/planner.dart#L178) | _Planner.build | FilledButton | child: Text( t( review ? 'Save plan&#124;योजना सहेजें&#124;योजना जतन करा&#124;Plan save karo' : 'Review&#124;जाँचें&#124; · onPressed: p[1] > days ? null : () { if (review) { Navigator.pop(context, p); } else { setState( |

## Flutter · claim_screen

[frontend/lib/features/insurance/claim_screen.dart](../../frontend/lib/features/insurance/claim_screen.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [107](../../frontend/lib/features/insurance/claim_screen.dart#L107) | _ClaimScreenState.content | ListenButton | enabled:!locked · text:summary |
| [113](../../frontend/lib/features/insurance/claim_screen.dart#L113) | _ClaimScreenState.content | ListTile | title:Text(entry.value+(['incident_date','location','description','impact'].contains(entry.key)? · onTap:draft&&!locked?()=>edit(entry.key,entry.value,fields[entry.key]??''):null · subtitle:Text((review['conflicts']??[]).contains(entry.key)?t('Conflicting answers','विरोधी जवाब · trailing:draft?const Icon(Icons.edit_outlined):null |
| [130](../../frontend/lib/features/insurance/claim_screen.dart#L130) | _ClaimScreenState.content | FilledButton | onPressed:locked?null:()=>submit(false) · child:Text(t('Confirm simulated submission','डेमो दावा भेजें','डेमो दावा पाठवा')) |
| [132](../../frontend/lib/features/insurance/claim_screen.dart#L132) | _ClaimScreenState.content | TextButton | onPressed:locked?null:()=>submit(true) · child:Text(t('Confirm with simulated timeout','देरी के साथ भेजें','विलंबासह पाठवा')) |
| [135](../../frontend/lib/features/insurance/claim_screen.dart#L135) | _ClaimScreenState.content | FilledButton | onPressed:locked?null:()=>submit(false) · child:Text(t('Retry acknowledgement','फिर पुष्टि लें','पुन्हा पोच मिळवा')) |
| [137](../../frontend/lib/features/insurance/claim_screen.dart#L137) | _ClaimScreenState.content | FilledButton | onPressed:locked?null: ()=>request(endpoint:'/demo/advance',body:{'claim_id':widget.id,'revision · child:Text(t('Simulate insurer review','डेमो जाँच शुरू करें','डेमो तपासणी सुरू करा')) |
| [149](../../frontend/lib/features/insurance/claim_screen.dart#L149) | _ClaimScreenState.build | IconButton | icon:const Icon(Icons.refresh) · onPressed:busy?null:()=>request() |
| [180](../../frontend/lib/features/insurance/claim_screen.dart#L180) | _EditorState.build | TextField | controller:controller · onChanged:(_)=>setState(()=>uncertain=false) · enabled:!active · minLines:1 |
| [181](../../frontend/lib/features/insurance/claim_screen.dart#L181) | _EditorState.build | TextButton | onPressed:()=>setState(()=>uncertain=false) · child:Text(tr(context,'Transcript checked','जाँच लिया','तपासले')) |
| [182](../../frontend/lib/features/insurance/claim_screen.dart#L182) | _EditorState.build | VoiceInput | controller:controller · onVoice:(){} · onUncertain:(v)=>setState(()=>uncertain=v) · onActivity:(v)=>setState(()=>active=v) |
| [185](../../frontend/lib/features/insurance/claim_screen.dart#L185) | _EditorState.build | TextButton | onPressed:()=>Navigator.pop(context) · child:Text(MaterialLocalizations.of(context).cancelButtonLabel) |
| [186](../../frontend/lib/features/insurance/claim_screen.dart#L186) | _EditorState.build | FilledButton | onPressed:active&#124;&#124;uncertain?null:()=>Navigator.pop(context,controller.text.trim()) · child:Text(tr(context,'Save','सहेजें','जतन करा')) |

## Flutter · evidence_tile

[frontend/lib/features/insurance/evidence_tile.dart](../../frontend/lib/features/insurance/evidence_tile.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [85](../../frontend/lib/features/insurance/evidence_tile.dart#L85) | _Evidence.act | TextButton | child: Text(t('Cancel&#124;रद्द करें&#124;रद्द करा&#124;Cancel')) · onPressed: () => Navigator.pop(ctx, false) |
| [89](../../frontend/lib/features/insurance/evidence_tile.dart#L89) | _Evidence.act | FilledButton | child: Text(confirm) · onPressed: () => Navigator.pop(ctx, true) |
| [148](../../frontend/lib/features/insurance/evidence_tile.dart#L148) | _Evidence.build | TextButton.icon | icon: const Icon(Icons.upload_file) · label: Text( t( widget.meta == null ? 'Upload&#124;अपलोड करें&#124;अपलोड करा&#124;Upload karo' : 'Replace&#124;बदलें · onPressed: disabled ? null : () => act('put') |
| [160](../../frontend/lib/features/insurance/evidence_tile.dart#L160) | _Evidence.build | TextButton | child: Text( t('Download&#124;डाउनलोड करें&#124;डाउनलोड करा&#124;Download karo'), ) · onPressed: disabled ? null : () => act('get') |
| [167](../../frontend/lib/features/insurance/evidence_tile.dart#L167) | _Evidence.build | TextButton | child: Text(t('Remove&#124;हटाएँ&#124;हटवा&#124;Hatao')) · onPressed: disabled ? null : () => act('delete') |

## Flutter · loan_journey

[frontend/lib/features/loan/loan_journey.dart](../../frontend/lib/features/loan/loan_journey.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [92](../../frontend/lib/features/loan/loan_journey.dart#L92) | _LoanJourneyState.planInputs | input | cash · '$balanceLabel (₹)' |
| [93](../../frontend/lib/features/loan/loan_journey.dart#L93) | _LoanJourneyState.planInputs | CheckboxListTile | title:Text(t('I confirm this amount is available now, before future income or bills.', 'यह अभी क · value:balanceConfirmed · onChanged:locked?null:(v)=>setState(()=>balanceConfirmed=v==true) |
| [100](../../frontend/lib/features/loan/loan_journey.dart#L100) | _LoanJourneyState.planInputs | input | workdays · t('Planned workdays before taking leave','छुट्टी से पहले तय काम के दिन','रजा घेण्यापूर्वी ठरलेले |
| [101](../../frontend/lib/features/loan/loan_journey.dart#L101) | _LoanJourneyState.planInputs | input | rate · t('Estimated pay per workday (₹)','काम के दिन की अनुमानित कमाई (₹)','कामाच्या दिवसाची अंदाजित कम |
| [103](../../frontend/lib/features/loan/loan_journey.dart#L103) | _LoanJourneyState.planInputs | button | t('Use estimated pay from demo history','डेमो की अनुमानित कमाई लें','डेमोचा कमाईचा अंदाज वापरा') · ()=>setState((){ rate.text=rupees(history!['suggested_income_per_workday_paise']); historyUsed=t |
| [107](../../frontend/lib/features/loan/loan_journey.dart#L107) | _LoanJourneyState.planInputs | input | spend · '$workCost (₹)' |
| [108](../../frontend/lib/features/loan/loan_journey.dart#L108) | _LoanJourneyState.planInputs | input | restSpend · '$restCost (₹)' |
| [109](../../frontend/lib/features/loan/loan_journey.dart#L109) | _LoanJourneyState.planInputs | input | inflow · t('Other expected income (₹)','अन्य अनुमानित आय (₹)','इतर अपेक्षित उत्पन्न (₹)') |
| [110](../../frontend/lib/features/loan/loan_journey.dart#L110) | _LoanJourneyState.planInputs | input | bills · t('Other outstanding bills before EMI (₹)','किस्त से पहले अन्य देय बिल (₹)','हप्त्यापूर्वी इतर द |
| [111](../../frontend/lib/features/loan/loan_journey.dart#L111) | _LoanJourneyState.planInputs | CheckboxListTile | title:Text(t('Other bills exclude this EMI and the daily costs above.', 'अन्य बिल में यह किस्त औ · value:separateBills · onChanged:locked?null:(v)=>setState(()=>separateBills=v==true) |
| [159](../../frontend/lib/features/loan/loan_journey.dart#L159) | _LoanJourneyState.snapshot | ListenButton | enabled:!locked · text:lines |
| [160](../../frontend/lib/features/loan/loan_journey.dart#L160) | _LoanJourneyState.snapshot | button | t('Load fictional 90-day example','90 दिन का काल्पनिक उदाहरण लें','90 दिवसांचे काल्पनिक उदाहरण घ · ()=>loadHistory(sample:true) |
| [266](../../frontend/lib/features/loan/loan_journey.dart#L266) | _LoanJourneyState.button | FilledButton | onPressed:locked&#124;&#124;uncertain?null:fn · child:Text(title,textAlign:TextAlign.center) |
| [281](../../frontend/lib/features/loan/loan_journey.dart#L281) | _LoanJourneyState.terms | ExpansionTile | title:Text('$source') · leading:art('loan',42) · subtitle:Text(t('View source disclosure','मूल विवरण देखें','मूळ तपशील पहा')) · children:[ Padding(padding:const EdgeInsets.all(16),child:SelectableText(lines,style:const TextS |
| [283](../../frontend/lib/features/loan/loan_journey.dart#L283) | _LoanJourneyState.terms | ListenButton | text:lines |
| [290](../../frontend/lib/features/loan/loan_journey.dart#L290) | _LoanJourneyState.input | TextField | controller:c · enabled:!locked · onChanged:(_)=>setState((){uncertain=false;if(c==cash)balanceConfirmed=false;if(c==bills)separat · minLines:1 |
| [291](../../frontend/lib/features/loan/loan_journey.dart#L291) | _LoanJourneyState.input | TextButton | onPressed:locked?null:()=>setState(()=>uncertain=false) · child:Text(t('I reviewed the transcript','मैंने शब्द जाँचे हैं','मी मजकूर तपासला आहे')) |
| [293](../../frontend/lib/features/loan/loan_journey.dart#L293) | _LoanJourneyState.input | VoiceInput | controller:c · onVoice:(){voice=true;if(c==cash)balanceConfirmed=false;if(c==bills)separateBills=false;} · onUncertain:(v)=>setState(()=>uncertain=v) · onActivity:(v)=>setState(()=>activeMic=v?c:null) |
| [299](../../frontend/lib/features/loan/loan_journey.dart#L299) | _LoanJourneyState.journey | input | text · d['question'] |
| [300](../../frontend/lib/features/loan/loan_journey.dart#L300) | _LoanJourneyState.journey | ListenButton | enabled:!locked · text:d['question'] |
| [301](../../frontend/lib/features/loan/loan_journey.dart#L301) | _LoanJourneyState.journey | button | t('Confirm recall answer','उत्तर की पुष्टि करें','उत्तराची पुष्टी करा') · ()=>act('recall') |
| [313](../../frontend/lib/features/loan/loan_journey.dart#L313) | _LoanJourneyState.journey | ListenButton | text:d['summary'] |
| [317](../../frontend/lib/features/loan/loan_journey.dart#L317) | _LoanJourneyState.journey | button | t('Understand this offer','प्रस्ताव समझें','ऑफर समजून घ्या') · ()=>act('explain') |
| [318](../../frontend/lib/features/loan/loan_journey.dart#L318) | _LoanJourneyState.journey | button | t('Save summary','सारांश सहेजें','सारांश जतन करा') · ()=>act('finish') |
| [320](../../frontend/lib/features/loan/loan_journey.dart#L320) | _LoanJourneyState.journey | button | t('Compare my income and expenses','मेरी कमाई और खर्च की तुलना करें','माझे उत्पन्न व खर्च पाहा') · ()=>loadHistory() |
| [322](../../frontend/lib/features/loan/loan_journey.dart#L322) | _LoanJourneyState.journey | input | text · t('What could change? For example, ₹1,200 less income.','क्या बदल सकता है? जैसे ₹1,200 कम आय।',' |
| [324](../../frontend/lib/features/loan/loan_journey.dart#L324) | _LoanJourneyState.journey | button | t('Review inputs','जानकारी जाँचें','तपशील तपासा') · ()=>act('scenario') |
| [349](../../frontend/lib/features/loan/loan_journey.dart#L349) | _LoanJourneyState.journey | button | t('Confirm and calculate','पुष्टि करके गणना करें','पुष्टी करून गणना करा') · ()=>act('confirm') |
| [351](../../frontend/lib/features/loan/loan_journey.dart#L351) | _LoanJourneyState.journey | TextButton | onPressed:locked?null:()=>setState((){ editing=true; restore(s); }) · child:Text(t('Edit scenario','बदलाव करें','तपशील बदला')) |
| [357](../../frontend/lib/features/loan/loan_journey.dart#L357) | _LoanJourneyState.journey | button | t('Check my understanding','समझ जाँचें','समज तपासा') · ()=>act('teach_back') |
| [366](../../frontend/lib/features/loan/loan_journey.dart#L366) | _LoanJourneyState.journey | input | text · d['question'] |
| [367](../../frontend/lib/features/loan/loan_journey.dart#L367) | _LoanJourneyState.journey | ListenButton | text:d['question'] |
| [368](../../frontend/lib/features/loan/loan_journey.dart#L368) | _LoanJourneyState.journey | button | assessments.isEmpty?t('Confirm my answer','उत्तर की पुष्टि करें','उत्तराची पुष्टी करा'):t('Confi · ()=>act('answer') |
| [369](../../frontend/lib/features/loan/loan_journey.dart#L369) | _LoanJourneyState.journey | button | t('Save summary','सारांश सहेजें','सारांश जतन करा') · ()=>act('finish') |
| [374](../../frontend/lib/features/loan/loan_journey.dart#L374) | _LoanJourneyState.journey | button | t('Refresh recall status','स्थिति देखें','स्थिती पहा') · ()=>load(d['id']) |
| [380](../../frontend/lib/features/loan/loan_journey.dart#L380) | _LoanJourneyState.journey | TextButton | onPressed:locked?null:(){ text.clear();cash.clear();requests.clear();editing=false;voice=false;  · child:Text(t('Choose another offer','दूसरा प्रस्ताव चुनें','दुसरी ऑफर निवडा')) |
| [389](../../frontend/lib/features/loan/loan_journey.dart#L389) | _LoanJourneyState.build | IconButton | icon:const Icon(Icons.refresh) · onPressed:locked?null:()=>load(doc?['id']) |
| [399](../../frontend/lib/features/loan/loan_journey.dart#L399) | _LoanJourneyState.build | button | "${o['lender_name']} • ${money(o['principal_paise'])}" · ()=>start(o) |

## Flutter · onboarding_screen

[frontend/lib/features/onboarding/onboarding_screen.dart](../../frontend/lib/features/onboarding/onboarding_screen.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [60](../../frontend/lib/features/onboarding/onboarding_screen.dart#L60) | OnboardingScreen.build | SaathiCard | onTap: () => ref .read(languageProvider.notifier) .setLanguage(lang) · borderColor: isSelected ? AppColors.primaryBlue : AppColors.border · backgroundColor: isSelected ? const Color(0xFFEFF6FF) : AppColors.surface · child: Row( children: [ Icon( isSelected ? LucideIcons.circleCheck : LucideIcons.circle, color:  |
| [140](../../frontend/lib/features/onboarding/onboarding_screen.dart#L140) | OnboardingScreen.build | SaathiButton | label: l10n.getStarted · icon: LucideIcons.arrowRight · onPressed: () async { await ref .read(localPrefsProvider) .setOnboardingCompleted(true); if (con |

## Flutter · profile_shell_screen

[frontend/lib/features/profile/profile_shell_screen.dart](../../frontend/lib/features/profile/profile_shell_screen.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [31](../../frontend/lib/features/profile/profile_shell_screen.dart#L31) | ProfileShellScreen.build | IconButton | tooltip: tr(context, 'Settings', 'सेटिंग्स', 'सेटिंग्ज') · icon: const Icon(LucideIcons.settings, size: 20) · onPressed: () => context.push('/settings') |
| [41](../../frontend/lib/features/profile/profile_shell_screen.dart#L41) | ProfileShellScreen.build | ListTile | title:Text(tr(context,'My demo profile and income','मेरी डेमो प्रोफ़ाइल और आय','माझे डेमो प्रोफा · onTap:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>RiderContext(selectedLang.co · leading:const Icon(Icons.person_outline) · trailing:const Icon(Icons.chevron_right) |
| [96](../../frontend/lib/features/profile/profile_shell_screen.dart#L96) | ProfileShellScreen.build | ListTile | title: Text(lang.nativeLabel) · onTap: () => ref.read(languageProvider.notifier).setLanguage(lang) · contentPadding: EdgeInsets.zero · leading: Icon( active ? LucideIcons.circleCheck : LucideIcons.circle, color: active ? AppColors. |
| [146](../../frontend/lib/features/profile/profile_shell_screen.dart#L146) | ProfileShellScreen.build | SaathiButton | label: l10n.resetDemoButton · icon: LucideIcons.rotateCcw · onPressed: () async { await ref.read(homeDashboardProvider.notifier).resetDemo(); if (context.mo · variant: SaathiButtonVariant.secondary |

## Flutter · rider_context

[frontend/lib/features/profile/rider_context.dart](../../frontend/lib/features/profile/rider_context.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [68](../../frontend/lib/features/profile/rider_context.dart#L68) | _ContextState.newDemo | TextButton | onPressed:()=>Navigator.pop(c,false) · child:Text(MaterialLocalizations.of(c).cancelButtonLabel) |
| [69](../../frontend/lib/features/profile/rider_context.dart#L69) | _ContextState.newDemo | FilledButton | onPressed:()=>Navigator.pop(c,true) · child:Text(t('New demo','नया डेमो','नवीन डेमो')) |
| [85](../../frontend/lib/features/profile/rider_context.dart#L85) | _ContextState.confirm | TextButton | onPressed:()=>Navigator.pop(c,false) · child:Text(MaterialLocalizations.of(c).cancelButtonLabel) |
| [86](../../frontend/lib/features/profile/rider_context.dart#L86) | _ContextState.confirm | FilledButton | onPressed:()=>Navigator.pop(c,true) · child:Text(t('Replace','बदलें','बदला')) |
| [95](../../frontend/lib/features/profile/rider_context.dart#L95) | _ContextState.build | IconButton | icon:const Icon(Icons.refresh) · onPressed:busy?null:()=>load() |
| [104](../../frontend/lib/features/profile/rider_context.dart#L104) | _ContextState.build | TextButton | onPressed:newDemo · child:Text(t('Start separate demo','नया डेमो शुरू करें','नवीन डेमो सुरू करा')) |
| [106](../../frontend/lib/features/profile/rider_context.dart#L106) | _ContextState.build | TextField | controller:name · enabled:!busy · decoration:InputDecoration(labelText:t('Name','नाम','नाव')) |
| [107](../../frontend/lib/features/profile/rider_context.dart#L107) | _ContextState.build | TextField | controller:work · enabled:!busy · decoration:InputDecoration(labelText:t('Occupation','काम','व्यवसाय')) |
| [112](../../frontend/lib/features/profile/rider_context.dart#L112) | _ContextState.build | TextField | controller:rows · enabled:!busy · minLines:3 · maxLines:8 |
| [114](../../frontend/lib/features/profile/rider_context.dart#L114) | _ContextState.build | FilledButton | onPressed:busy?null:confirm · child:Text(t('Confirm and save','पुष्टि करें और सहेजें','पुष्टी करा व जतन करा')) |
| [115](../../frontend/lib/features/profile/rider_context.dart#L115) | _ContextState.build | TextButton | onPressed:busy?null:()=>load(sample:true) · child:Text(t('Use synthetic demo profile','डेमो उदाहरण लें','डेमो उदाहरण घ्या')) |

## Flutter · settings_screen

[frontend/lib/features/profile/settings_screen.dart](../../frontend/lib/features/profile/settings_screen.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [33](../../frontend/lib/features/profile/settings_screen.dart#L33) | SettingsScreen.build | PushSwitch |  |

## Flutter · case_coach

[frontend/lib/shared/case_coach.dart](../../frontend/lib/shared/case_coach.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [86](../../frontend/lib/shared/case_coach.dart#L86) | _CaseCoachState.build | TextButton.icon | icon:const Icon(Icons.lightbulb_outline) · label:Text(widget.kind=='claim'?t('Claim status','दावे की स्थिति','Claim status','दाव्याची स्थित · onPressed:locked?null:()=>ask('next',lang) |
| [90](../../frontend/lib/shared/case_coach.dart#L90) | _CaseCoachState.build | PopupMenuButton | icon:const Icon(Icons.tune) · enabled:!locked · onSelected:(v){style=v;ask('next',lang);} · itemBuilder:(_)=>[ PopupMenuItem(value:'plain',child:Text(t('Simple','सरल','Simple','सोपे'))), P |
| [94](../../frontend/lib/shared/case_coach.dart#L94) | _CaseCoachState.build | PopupMenuItem | value:'plain' · child:Text(t('Simple','सरल','Simple','सोपे')) |
| [95](../../frontend/lib/shared/case_coach.dart#L95) | _CaseCoachState.build | PopupMenuItem | value:'short' · child:Text(t('Brief','संक्षेप','Short mein','थोडक्यात')) |
| [96](../../frontend/lib/shared/case_coach.dart#L96) | _CaseCoachState.build | PopupMenuItem | value:'step by step' · child:Text(t('Step by step','चरणों में','Step by step','टप्प्याटप्प्याने')) |
| [98](../../frontend/lib/shared/case_coach.dart#L98) | _CaseCoachState.build | TextButton | onPressed:locked?null:()=>ask('income',lang) · child:Text(t('Income trend','आय का रुझान','Kamai ka trend','उत्पन्नाचा कल')) |
| [100](../../frontend/lib/shared/case_coach.dart#L100) | _CaseCoachState.build | TextButton | onPressed:locked?null:()=>ask('status',lang) · child:Text(t('Status','स्थिति','Status','स्थिती')) |
| [107](../../frontend/lib/shared/case_coach.dart#L107) | _CaseCoachState.build | ListenButton | enabled:!locked · text:lines.join('\n') |

## Flutter · journey

[frontend/lib/shared/journey.dart](../../frontend/lib/shared/journey.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [126](../../frontend/lib/shared/journey.dart#L126) | _Journey.play | ListenButton | enabled:!busy&&!recording · text:text |
| [128](../../frontend/lib/shared/journey.dart#L128) | _Journey.voiceControl | TextButton | onPressed:busy&#124;&#124;recording?null:()=>setState(()=>uncertain=false) · child:Text(t('I checked the transcript','मैंने शब्द जाँचे','मी मजकूर तपासला')) |
| [130](../../frontend/lib/shared/journey.dart#L130) | _Journey.voiceControl | VoiceInput | controller:input · enabled:!busy · onUncertain:(v)=>setState(()=>uncertain=v) · onActivity:(v){if(mounted)setState(()=>recording=v);} |
| [323](../../frontend/lib/shared/journey.dart#L323) | _Journey.action | FilledButton | child: Text(title) · onPressed: busy &#124;&#124; recording &#124;&#124; uncertain ? null : fn |
| [342](../../frontend/lib/shared/journey.dart#L342) | change | action | title · () => run(() async { ticket = await VoiceApi.call( "/tickets/${d['id']}", body: { 'action': op,  |
| [364](../../frontend/lib/shared/journey.dart#L364) | _Journey.receipt | ExpansionTile | title:Text(words(ref.watch(languageProvider))('Ticket history&#124;टिकट का इतिहास&#124;तिकिटाचा इतिहास&#124;Tic · children:[ for(final event in (d['events'] as List).whereType&lt;Map>().toList().reversed) ListTile |
| [368](../../frontend/lib/shared/journey.dart#L368) | _Journey.receipt | ListTile | title:Text(label(event['state'])) · leading:const Icon(Icons.history) · subtitle:Text(stamp(event['at'])) |
| [380](../../frontend/lib/shared/journey.dart#L380) | _Journey.receipt | change | 'guidance_seen' · t('I read the safety steps','मैंने सुरक्षा निर्देश पढ़े','मी सुरक्षा सूचना वाचल्या') |
| [391](../../frontend/lib/shared/journey.dart#L391) | _Journey.receipt | change | 'confirm' · t( 'Confirm simulated submission', 'डेमो शिकायत भेजें', 'डेमो तक्रार पाठवा', ) |
| [399](../../frontend/lib/shared/journey.dart#L399) | _Journey.receipt | change | 'confirm' · t('Confirm with simulated timeout','डेमो में देरी दिखाएँ','विलंब दाखवा') · timeout:true |
| [401](../../frontend/lib/shared/journey.dart#L401) | _Journey.receipt | TextButton | onPressed:busy&#124;&#124;recording?null:()=>setState((){ editing=true; input.text=d['narrative']; resolut · child:Text(t('Edit draft','मसौदा बदलें','मसुदा बदला')) |
| [407](../../frontend/lib/shared/journey.dart#L407) | _Journey.receipt | ChoiceChip | label:Text(label(r)) · selected:resolution==r · onSelected:busy&#124;&#124;recording?null:(_)=>setState(()=>resolution=r) |
| [414](../../frontend/lib/shared/journey.dart#L414) | _Journey.receipt | TextField | controller:input · onChanged:(_)=>setState(()=>uncertain=false) · enabled:!recording&&!busy · maxLines:4 |
| [416](../../frontend/lib/shared/journey.dart#L416) | _Journey.receipt | action | t('Save details','सहेजें','जतन करा') · ()=>run(()=>revise(editing? {'text':input.text,'resolution':resolution}:{'answer':input.text})) |
| [419](../../frontend/lib/shared/journey.dart#L419) | _Journey.receipt | action | t('Cancel edit','रद्द करें','रद्द करा') · ()=>setState((){editing=false;uncertain=false;input.clear();}) |
| [421](../../frontend/lib/shared/journey.dart#L421) | _Journey.receipt | action | t('I don’t know','पता नहीं','माहीत नाही') · ()=>run(()=>revise({'skip':true})) |
| [424](../../frontend/lib/shared/journey.dart#L424) | _Journey.receipt | change | 'confirm' · t('Retry acknowledgement','फिर पुष्टि लें','पुन्हा पोच मिळवा') |
| [440](../../frontend/lib/shared/journey.dart#L440) | _Journey.receipt | change | 'advance' · t( 'Simulate missed deadline', 'समय सीमा पार करें', 'मुदत ओलांडून दाखवा', ) |
| [450](../../frontend/lib/shared/journey.dart#L450) | _Journey.receipt | change | 'accept' · t('Accept demo closure','डेमो बंद करें','डेमो बंद करा') |
| [453](../../frontend/lib/shared/journey.dart#L453) | _Journey.receipt | change | 'reopen' · t('Reopen ticket','फिर खोलें','पुन्हा उघडा') |
| [455](../../frontend/lib/shared/journey.dart#L455) | _Journey.receipt | change | 'resolve' · t('Simulate resolution', 'समाधान दिखाएँ', 'निराकरण दाखवा') |
| [460](../../frontend/lib/shared/journey.dart#L460) | _Journey.receipt | action | t('Refresh tickets', 'टिकट देखें', 'तिकिटे तपासा') · () => run(load) |
| [505](../../frontend/lib/shared/journey.dart#L505) | _Journey.build | TextButton.icon | icon: const Icon(Icons.phone) · label: Text(mode=='insurance'&#124;&#124;mode=='speak'?l.emergencyBannerTitle:'1930 · cybercrime.gov.in') · onPressed: () => context.push('/emergency') |
| [546](../../frontend/lib/shared/journey.dart#L546) | _Journey.build | action | t('Reload','फिर लोड करें','पुन्हा लोड करा') · ()=>run(()async{ if(ticket!=null){ ticket=await VoiceApi.call("/tickets/${ticket!['id']}"); edit |
| [565](../../frontend/lib/shared/journey.dart#L565) | _Journey.build | action | t('Refresh', 'फिर देखें', 'पुन्हा तपासा') · () => run(load) |
| [570](../../frontend/lib/shared/journey.dart#L570) | _Journey.build | ListTile | title: Text(d['reference'] ?? label('review')) · onTap: () => setState(() => ticket = d) · subtitle: Text(label(d['state'])) |
| [575](../../frontend/lib/shared/journey.dart#L575) | _Journey.build | action | topics['complaint']! · () => context.push('/suraksha/complaint') |
| [581](../../frontend/lib/shared/journey.dart#L581) | _Journey.build | TextButton.icon | icon:const Icon(Icons.history) · label:Text(words(ref.watch(languageProvider))('Continue a saved case&#124;पुराना केस खोलें&#124;जुने प्रकर · onPressed:busy&#124;&#124;recording?null:()=>run(showRecent) |
| [583](../../frontend/lib/shared/journey.dart#L583) | _Journey.build | ListTile | title:Text([caseLabel(context,item['kind']),caseLabel(context,item['state'])].join(' · ')) · onTap:busy&#124;&#124;recording?null:()async{await context.push(item['route']);if(mounted)await run(showRe · subtitle:Text([if(item['reference']!=null)item['reference'],localTime(item['updated_at'])].join( · trailing:const Icon(Icons.chevron_right) |
| [588](../../frontend/lib/shared/journey.dart#L588) | _Journey.build | TextButton | onPressed:()=>context.push('/history') · child:Text(l.navCases) |
| [598](../../frontend/lib/shared/journey.dart#L598) | _Journey.build | ChoiceChip | label:Text(id=='rider-accident'?t('Accident','दुर्घटना','अपघात'):t('Incident','घटना','घटना')) · selected:policy==id · onSelected:busy&#124;&#124;recording?null:(_)=>setState(()=>policy=id) |
| [601](../../frontend/lib/shared/journey.dart#L601) | _Journey.build | action | t('Review claim','दावा जाँचें','दावा तपासा') · ()=>run(openDraft) |
| [617](../../frontend/lib/shared/journey.dart#L617) | _Journey.build | TextField | controller: input · enabled: !busy && !recording · onChanged: (_) => setState((){ request = const Uuid().v4(); uncertain=false; if(mode=='checker') · minLines: 2 |
| [636](../../frontend/lib/shared/journey.dart#L636) | _Journey.build | ChoiceChip | label: Text(label(r)) · selected: resolution == r · onSelected: busy ? null : (_) => setState(() { resolution = r; request = const Uuid().v4(); }) |
| [648](../../frontend/lib/shared/journey.dart#L648) | _Journey.build | action | mode == 'complaint' ? label('review') : t('Continue', 'आगे बढ़ें', 'पुढे जा') · () => run(send) |
| [655](../../frontend/lib/shared/journey.dart#L655) | _Journey.build | action | t('Use this report for a support draft','इससे शिकायत बनाएँ','यावरून तक्रार बनवा') · ()=>setState((){ mode='complaint'; message=''; request=const Uuid().v4(); }) |
| [664](../../frontend/lib/shared/journey.dart#L664) | _Journey.build | TextButton | child: Text(entry.value) · onPressed: busy &#124;&#124; recording ? null : () => setState(() { urgent=false; mode = entry.key; messag |
| [707](../../frontend/lib/shared/journey.dart#L707) | Emergency.build | ListTile | title: Text(line) · leading: const Icon(Icons.check_circle_outline) |

## Flutter · push

[frontend/lib/shared/push.dart](../../frontend/lib/shared/push.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [107](../../frontend/lib/shared/push.dart#L107) | PushService._init | SnackBarAction | label: const { 'hi': 'देखें', 'mr': 'पाहा', 'hinglish': 'Dekho', }[language] ?? 'View' · onPressed: () => open?.call() |
| [201](../../frontend/lib/shared/push.dart#L201) | PushSwitch.build | SwitchListTile | title: Text( t( 'Case notifications&#124;केस की सूचनाएँ&#124;प्रकरणाच्या सूचना&#124;Case notifications', ), ) · value: push.enabled · onChanged: push.busy &#124;&#124; (!push.configured && !push.enabled) ? null : (v) { if (v) { push.enable( · secondary: const Icon(Icons.notifications_outlined) |

## Flutter · speech_controls

[frontend/lib/shared/speech_controls.dart](../../frontend/lib/shared/speech_controls.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [37](../../frontend/lib/shared/speech_controls.dart#L37) | _permission | TextButton | onPressed:()=>Navigator.pop(c,false) · child:Text(MaterialLocalizations.of(c).cancelButtonLabel) |
| [38](../../frontend/lib/shared/speech_controls.dart#L38) | _permission | FilledButton | onPressed:()=>Navigator.pop(c,true) · child:Text(t('Allow','अनुमति दें','परवानगी द्या')) |
| [100](../../frontend/lib/shared/speech_controls.dart#L100) | _ListenState.build | TextButton.icon | icon:const Icon(Icons.volume_up) · label:Text(tr(context,'Listen','सुनें','ऐका')) · onPressed:widget.enabled&&!busy?listen:null |
| [219](../../frontend/lib/shared/speech_controls.dart#L219) | _VoiceState.action | TextButton | onPressed:onTap · child:Text(title) |
| [225](../../frontend/lib/shared/speech_controls.dart#L225) | _VoiceState.build | FilledButton.icon | icon: Icon(recording ? Icons.stop : Icons.mic) · label: Text( recording ? t( 'Stop and transcribe', 'रोकें और लिखें', 'थांबा व मजकूर मिळवा', ) :  · onPressed: busy &#124;&#124; (!widget.enabled && !recording) &#124;&#124; pending != null ? null : () => run(mic) |
| [252](../../frontend/lib/shared/speech_controls.dart#L252) | _VoiceState.build | action | t( 'Retry this segment', 'फिर कोशिश करें', 'पुन्हा प्रयत्न करा', ) · () => run(transcribePending) |
| [260](../../frontend/lib/shared/speech_controls.dart#L260) | _VoiceState.build | TextButton | child: Text( t( 'Discard recording', 'रिकॉर्डिंग हटाएँ', 'रेकॉर्डिंग हटवा', ), ) · onPressed: () => setState(() { pending = null; widget.onActivity?.call(false); error = ''; }) |

## Flutter · saathi_button

[frontend/lib/shared/widgets/saathi_button.dart](../../frontend/lib/shared/widgets/saathi_button.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [49](../../frontend/lib/shared/widgets/saathi_button.dart#L49) | SaathiButton.build | OutlinedButton | onPressed: effectiveOnPressed · child: child |
| [56](../../frontend/lib/shared/widgets/saathi_button.dart#L56) | SaathiButton.build | ElevatedButton | onPressed: effectiveOnPressed · style: ElevatedButton.styleFrom(backgroundColor: bgColor) · child: child |

## Flutter · saathi_card

[frontend/lib/shared/widgets/saathi_card.dart](../../frontend/lib/shared/widgets/saathi_card.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [32](../../frontend/lib/shared/widgets/saathi_card.dart#L32) | SaathiCard.build | InkWell | onTap: onTap · child: content |

## Flutter · state_views

[frontend/lib/shared/widgets/state_views.dart](../../frontend/lib/shared/widgets/state_views.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [57](../../frontend/lib/shared/widgets/state_views.dart#L57) | ErrorStateView.build | SaathiButton | label: switch(Localizations.localeOf(context).languageCode){ 'hi' => 'फिर कोशिश करें', 'mr' => ' · icon: LucideIcons.refreshCw · onPressed: onRetry · variant: SaathiButtonVariant.secondary |

## Outside imports · scaffold_with_nav

[frontend/lib/app/scaffold_with_nav.dart](../../frontend/lib/app/scaffold_with_nav.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [41](../../frontend/lib/app/scaffold_with_nav.dart#L41) | ScaffoldWithNavBar.build | _NavTabItem | icon: LucideIcons.house · label: l10n.navHome · selected: currentIdx == 0 · onTap: () => navigationShell.goBranch(0) |
| [47](../../frontend/lib/app/scaffold_with_nav.dart#L47) | ScaffoldWithNavBar.build | _NavTabItem | icon: LucideIcons.folderKanban · label: l10n.navCases · selected: currentIdx == 1 · onTap: () => navigationShell.goBranch(1) |
| [58](../../frontend/lib/app/scaffold_with_nav.dart#L58) | ScaffoldWithNavBar.build | InkWell | onTap: () => showSaathiVoiceSheet(context) · borderRadius: BorderRadius.circular(28) · child: Center( child: Container( width: 48, height: 48, decoration: BoxDecoration( gradient: con |
| [92](../../frontend/lib/app/scaffold_with_nav.dart#L92) | ScaffoldWithNavBar.build | _NavTabItem | icon: LucideIcons.shieldCheck · label: l10n.navSuraksha · selected: currentIdx == 2 · onTap: () => navigationShell.goBranch(2) |
| [98](../../frontend/lib/app/scaffold_with_nav.dart#L98) | ScaffoldWithNavBar.build | _NavTabItem | icon: LucideIcons.user · label: l10n.navProfile · selected: currentIdx == 3 · onTap: () => navigationShell.goBranch(3) |
| [130](../../frontend/lib/app/scaffold_with_nav.dart#L130) | _NavTabItem.build | InkWell | onTap: onTap · child: Column( mainAxisAlignment: MainAxisAlignment.center, children: [ AnimatedContainer( durat |

## Outside imports · home_screen

[frontend/lib/features/home/home_screen.dart](../../frontend/lib/features/home/home_screen.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [32](../../frontend/lib/features/home/home_screen.dart#L32) | HomeScreen.build | ErrorStateView | onRetry: () => ref.read(homeDashboardProvider.notifier).refresh() · message: err.toString() |
| [46](../../frontend/lib/features/home/home_screen.dart#L46) | HomeScreen.build | RefreshIndicator | onRefresh: () => ref.read(homeDashboardProvider.notifier).refresh() · child: ListView( padding: const EdgeInsets.fromLTRB( AppSpacing.lg, AppSpacing.sm, AppSpacing.lg |
| [93](../../frontend/lib/features/home/home_screen.dart#L93) | HomeScreen.build | PopupMenuButton | tooltip: l10n.languageSetting · onSelected: (lang) => ref .read(languageProvider.notifier) .setLanguage(lang) · initialValue: currentLang · itemBuilder: (context) => SaathiLanguage.values .map( (lang) => PopupMenuItem&lt;SaathiLanguage>( v |
| [101](../../frontend/lib/features/home/home_screen.dart#L101) | HomeScreen.build | PopupMenuItem | child: Text(lang.nativeLabel) · value: lang |
| [145](../../frontend/lib/features/home/home_screen.dart#L145) | HomeScreen.build | InkWell | onTap: () => context.go('/profile') · customBorder: const CircleBorder() · child: CircleAvatar( radius: 16, backgroundColor: AppColors.primaryNavy, child: Text( initials.i |
| [205](../../frontend/lib/features/home/home_screen.dart#L205) | HomeScreen.build | InkWell | onTap: () => context.push('/emergency') · borderRadius: BorderRadius.circular( AppSpacing.radiusXl, ) · child: Padding( padding: const EdgeInsets.symmetric( horizontal: 12, vertical: 9, ), child: Row( |
| [242](../../frontend/lib/features/home/home_screen.dart#L242) | HomeScreen.build | VoiceHeroSection | onTapMic: () => showSaathiVoiceSheet(context) |

## Outside imports · service_tiles_row

[frontend/lib/features/home/widgets/service_tiles_row.dart](../../frontend/lib/features/home/widgets/service_tiles_row.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [18](../../frontend/lib/features/home/widgets/service_tiles_row.dart#L18) | ServiceTilesRow.build | _ServiceTileData | title: l10n.loanTileTitle · icon: LucideIcons.coins · onTap: () => context.push('/loan') · bgColor: const Color(0xFFE8F1FF) |
| [27](../../frontend/lib/features/home/widgets/service_tiles_row.dart#L27) | ServiceTilesRow.build | _ServiceTileData | title: l10n.claimTileTitle · icon: LucideIcons.car · onTap: () => context.push('/insurance') · bgColor: const Color(0xFFFFF0E5) |
| [36](../../frontend/lib/features/home/widgets/service_tiles_row.dart#L36) | ServiceTilesRow.build | _ServiceTileData | title: l10n.scamTileTitle · icon: LucideIcons.shieldAlert · onTap: () => context.push('/suraksha/checker') · bgColor: const Color(0xFFEFEBFF) |
| [146](../../frontend/lib/features/home/widgets/service_tiles_row.dart#L146) | _ServiceTileCard.build | InkWell | onTap: data.onTap · child: Padding( padding: const EdgeInsets.symmetric( horizontal: AppSpacing.sm, vertical: AppSpa |

## Outside imports · voice_hero_section

[frontend/lib/features/home/widgets/voice_hero_section.dart](../../frontend/lib/features/home/widgets/voice_hero_section.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [116](../../frontend/lib/features/home/widgets/voice_hero_section.dart#L116) | _VoiceHeroSectionState.build | InkWell | onTap: widget.onTapMic · customBorder: const CircleBorder() · child: Container( width: 108, height: 108, decoration: BoxDecoration( shape: BoxShape.circle, co |
| [196](../../frontend/lib/features/home/widgets/voice_hero_section.dart#L196) | _VoiceHeroSectionState.build | InkWell | onTap: widget.onTapMic · borderRadius: BorderRadius.circular(AppSpacing.radiusXl) · child: Container( padding: const EdgeInsets.symmetric( horizontal: 20, vertical: 10, ), decorati |

## React · App

[saathi-react/src/App.jsx](../../saathi-react/src/App.jsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [60](../../saathi-react/src/App.jsx#L60) | Menu | Popover.Trigger | aria-label={title} · className={'menuTrigger ' + style} · {trigger} |
| [86](../../saathi-react/src/App.jsx#L86) | Header | button | onClick={() => go('home')} · className="brand" · {t(labels.brand)} |
| [92](../../saathi-react/src/App.jsx#L92) | Header | a | key={key} · href={'#' + key} · aria-current={key === route ? 'page' : undefined} |
| [109](../../saathi-react/src/App.jsx#L109) | Header | button | aria-label={t(labels.ask)} · onClick={openChat} · className="mobileAsk" |
| [125](../../saathi-react/src/App.jsx#L125) | Header | Popover.Close | onClick={() => update({ lang: i })} · key={i} · aria-pressed={lang === i} · {name} |
| [144](../../saathi-react/src/App.jsx#L144) | Header | button | onClick={() => update({ read: true })} · className="link" · {t('Mark read&#124;पढ़ लिया&#124;वाचले&#124;Padh liya')} |
| [149](../../saathi-react/src/App.jsx#L149) | Header | Popover.Close | onClick={() => { update({ read: true }) go('loans') }} · {t(labels.due)} · · · {when(data.due + 'T12:00', lang)} |
| [159](../../saathi-react/src/App.jsx#L159) | Header | Popover.Close | onClick={() => { update({ read: true }) go(r.kind, r.id) }} · key={r.id} · {t(labels[titles[r.kind]])} · · |
| [188](../../saathi-react/src/App.jsx#L188) | Header | Switch | aria-label={t('Dark mode&#124;डार्क मोड&#124;गडद रंग&#124;Dark mode')} · onCheckedChange={(v) => update({ dark: v })} · checked={data.dark} |
| [194](../../saathi-react/src/App.jsx#L194) | Header | Popover.Close | onClick={reset} · {t('Reset demo&#124;डेमो रीसेट करें&#124;डेमो पुन्हा सुरू करा&#124;Demo reset karo')} |
| [203](../../saathi-react/src/App.jsx#L203) | Header | button | onClick={openChat} · className="floating row" |
| [328](../../saathi-react/src/App.jsx#L328) | App | button | aria-label={t(labels.back)} · onClick={() => go(id ? route : 'home')} · className="iconbtn" |
| [348](../../saathi-react/src/App.jsx#L348) | App | Action | onClick={() => go('cases')} · {t(labels.cases)} |
| [365](../../saathi-react/src/App.jsx#L365) | App | button | aria-label={t(labels.ask)} · onClick={() => open(true)} · className="floating row" |
| [381](../../saathi-react/src/App.jsx#L381) | App | Action | onClick={() => { setData({ ...seed(), lang, dark: data.dark }) setHidden(false) confirm(false) g · {t('Reset&#124;रीसेट&#124;पुन्हा सुरू करा&#124;Reset')} |

## React · Assistant

[saathi-react/src/Assistant.jsx](../../saathi-react/src/Assistant.jsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [144](../../saathi-react/src/Assistant.jsx#L144) | Assistant | Listen | text={greeting} |
| [152](../../saathi-react/src/Assistant.jsx#L152) | Assistant | Listen | text={answer} |
| [155](../../saathi-react/src/Assistant.jsx#L155) | Assistant | button | onClick={() => { close() go(path, id) }} · className="link" · {t(label)} |
| [174](../../saathi-react/src/Assistant.jsx#L174) | Assistant | button | onClick={() => ask(t(title), key)} · key={key} · {t(title)} |
| [179](../../saathi-react/src/Assistant.jsx#L179) | Assistant | form | onSubmit={(e) => { e.preventDefault() if (text.trim()) ask(text.trim()) }} · className="row chatinput" |
| [186](../../saathi-react/src/Assistant.jsx#L186) | Assistant | VoiceField | label={t(labels.ask)} · value={text} · onChange={set} · placeholder={t('Speak or type…&#124;बोलें या लिखें…&#124;बोला किंवा लिहा…&#124;Bolo ya likho…')} |
| [192](../../saathi-react/src/Assistant.jsx#L192) | Assistant | button | aria-label={t('Send&#124;भेजें&#124;पाठवा&#124;Bhejo')} · className="btn primary" · disabled={!text.trim()} |

## React · Cases

[saathi-react/src/Cases.jsx](../../saathi-react/src/Cases.jsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [89](../../saathi-react/src/Cases.jsx#L89) | Guidance | Listen | text={t(support)} |
| [93](../../saathi-react/src/Cases.jsx#L93) | Guidance | a | className="btn emergencyTel" · href="tel:1930" · {t('Call 1930&#124;1930 पर कॉल करें&#124;1930 वर फोन करा&#124;1930 par call')} |
| [97](../../saathi-react/src/Cases.jsx#L97) | Guidance | a | className="link" · target="_blank" · rel="noreferrer" · href="https://www.cybercrime.gov.in/" |
| [128](../../saathi-react/src/Cases.jsx#L128) | Checker | VoiceField | label={t('Message&#124;संदेश&#124;संदेश&#124;Message')} · value={text} · onChange={(v) => { set(v) check(false) }} · multi |
| [138](../../saathi-react/src/Cases.jsx#L138) | Checker | button | onClick={() => { set(t(sampleSMS)) check(false) }} · className="link" · {t(sample)} |
| [147](../../saathi-react/src/Cases.jsx#L147) | Checker | Action | onClick={() => check(true)} · disabled={!text.trim()} · {t('Scan for warning signs&#124;संकेत जाँचें&#124;धोक्याचे संकेत तपासा&#124;Warning signs dekho')} |
| [166](../../saathi-react/src/Cases.jsx#L166) | Checker | button | onClick={() => go('fraud', 'new')} · className="link" · {t(labels.report)} |
| [287](../../saathi-react/src/Cases.jsx#L287) | Form | button | onClick={takeSample} · className="link" · {t(sample)} |
| [296](../../saathi-react/src/Cases.jsx#L296) | Form | input | type="checkbox" · onChange={(e) => agree(e.target.checked)} · checked={consent} |
| [303](../../saathi-react/src/Cases.jsx#L303) | Form | Action | onClick={() => { show(false) agree(false) }} · secondary · {t(labels.edit)} |
| [312](../../saathi-react/src/Cases.jsx#L312) | Form | Action | onClick={() => finish('sent')} · disabled={!consent &#124;&#124; !ready} · {t('Submit demo&#124;डेमो जमा करें&#124;डेमो सादर करा&#124;Demo submit karo')} |
| [337](../../saathi-react/src/Cases.jsx#L337) | Form | button | onClick={() => update({ [k]: i, ...(k === 'channel' && i === 3 ? { amount: '' } : {}) }) } · key={i} · aria-pressed={d[k] === i} · {t(s)} |
| [354](../../saathi-react/src/Cases.jsx#L354) | Form | input | type="date" · value={d.date &#124;&#124; ''} · onChange={(e) => update({ date: e.target.value })} · max={iso(today())} |
| [366](../../saathi-react/src/Cases.jsx#L366) | Form | input | value={d.amount &#124;&#124; ''} · onChange={(e) => update({ amount: e.target.value })} · placeholder="₹" · inputMode="decimal" |
| [375](../../saathi-react/src/Cases.jsx#L375) | Form | VoiceField | label={label} · value={d[k]} · onChange={(v) => update({ [k]: v })} · key={k} |
| [389](../../saathi-react/src/Cases.jsx#L389) | Form | button | onClick={() => update({ [k]: !d[k] })} · key={k} · aria-pressed={!!d[k]} · {t(fields[k])} |
| [406](../../saathi-react/src/Cases.jsx#L406) | Form | Action | onClick={() => finish('draft')} · secondary · disabled={sensitive &#124;&#124; !validDate &#124;&#124; !validAmount} · {t('Save draft&#124;मसौदा सहेजें&#124;मसुदा जतन करा&#124;Draft save karo')} |
| [413](../../saathi-react/src/Cases.jsx#L413) | Form | Action | onClick={() => { show(true) window.scrollTo(0, 0) }} · disabled={!ready} · arrow · {t(labels.review)} |
| [471](../../saathi-react/src/Cases.jsx#L471) | Receipt | Action | onClick={() => advance('escalated')} · {t('Simulate escalation&#124;आगे भेजने का अभ्यास&#124;पुढे पाठवण्याचा सराव&#124;Escalation demo')} |
| [474](../../saathi-react/src/Cases.jsx#L474) | Receipt | Action | onClick={() => advance('proposed')} · secondary · {t('Simulate response&#124;जवाब का अभ्यास&#124;उत्तराचा सराव&#124;Response demo')} |
| [479](../../saathi-react/src/Cases.jsx#L479) | Receipt | Action | onClick={() => advance('done')} · {t('Simulate closure&#124;मामला पूरा करने का अभ्यास&#124;प्रकरण बंद करण्याचा सराव&#124;Closure demo')} |
| [483](../../saathi-react/src/Cases.jsx#L483) | Receipt | Action | onClick={() => advance('more')} · {t('Simulate follow-up&#124;अगले सवाल का अभ्यास&#124;पुढील प्रश्नाचा सराव&#124;Follow-up demo')} |
| [489](../../saathi-react/src/Cases.jsx#L489) | Receipt | VoiceField | label={t( 'Where did you receive treatment?&#124;इलाज कहाँ हुआ?&#124;उपचार कुठे झाले?&#124;Ilaaj kahaan hua?',  · value={note} · onChange={set} |
| [496](../../saathi-react/src/Cases.jsx#L496) | Receipt | Action | onClick={() => advance('sent', { ...r.data, note })} · disabled={!note.trim() &#124;&#124; invalidSecrets(note)} · {t('Add to case&#124;जानकारी जोड़ें&#124;माहिती जोडा&#124;Jaankari jodo')} |
| [505](../../saathi-react/src/Cases.jsx#L505) | Receipt | Action | onClick={() => advance('proposed')} · {t('Simulate response&#124;जवाब का अभ्यास&#124;उत्तराचा सराव&#124;Response demo')} |
| [517](../../saathi-react/src/Cases.jsx#L517) | Receipt | input | type="checkbox" · onChange={(e) => agree(e.target.checked)} · checked={confirm} |
| [521](../../saathi-react/src/Cases.jsx#L521) | Receipt | Action | onClick={() => advance('done')} · disabled={!confirm} · {t('Close case&#124;मामला बंद करें&#124;प्रकरण बंद करा&#124;Case band karo')} |
| [524](../../saathi-react/src/Cases.jsx#L524) | Receipt | Action | onClick={() => advance('sent')} · secondary · {t('Reopen&#124;फिर खोलें&#124;पुन्हा उघडा&#124;Phir kholo')} |
| [549](../../saathi-react/src/Cases.jsx#L549) | Receipt | summary | {t(labels.details)} |
| [552](../../saathi-react/src/Cases.jsx#L552) | Receipt | Action | onClick={download} · secondary · {t(
          'Download demo receipt&#124;डेमो रसीद डाउनलोड करें&#124;डेमो पावती डाउनलोड करा&#124;Demo receipt  |
| [578](../../saathi-react/src/Cases.jsx#L578) | Cases | button | onClick={() => go(kind, path)} · key={path} · aria-current={id === path ? 'page' : undefined} · {t(s)} |
| [594](../../saathi-react/src/Cases.jsx#L594) | Cases | button | onClick={() => go(kind, r.id)} · key={r.id} · className="row miniRecord" |

## React · Home

[saathi-react/src/Home.jsx](../../saathi-react/src/Home.jsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [50](../../saathi-react/src/Home.jsx#L50) | Records | button | onClick={() => go('cases')} · className="link" · {t(labels.view)} |
| [56](../../saathi-react/src/Home.jsx#L56) | Records | MagneticFilters | label={t(labels.cases)} · selected={filter} · onSelect={set} · options={['all', 'loans', 'insurance', 'fraud'].map((k) => ({ key: k, text: t(labels[k] &#124;&#124; 'All&#124; |
| [72](../../saathi-react/src/Home.jsx#L72) | Records | button | onClick={() => go(r.kind, r.id)} · className="record" · key={r.id} |
| [145](../../saathi-react/src/Home.jsx#L145) | Chart | div | aria-label={t('Daily amounts&#124;रोज़ की रकम&#124;रोजची रक्कम&#124;Roz ki rakam')} · onKeyDown={(e) => { if (['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'Home', 'End'].inclu · onPointerMove={(e) => { const b = e.currentTarget.getBoundingClientRect() setIdx(Math.min(n - 1, · onClick={(e) => { if (e.detail) { const b = e.currentTarget.getBoundingClientRect() setIdx(Math. |
| [270](../../saathi-react/src/Home.jsx#L270) | Cash | button | aria-label={t( hidden ? 'Show amounts&#124;रकम दिखाएँ&#124;रक्कम दाखवा&#124;Rakam dikhao' : 'Hide amounts&#124;रकम छ · onClick={() => setHidden(!hidden)} · className="eye" · aria-pressed={hidden} |
| [285](../../saathi-react/src/Home.jsx#L285) | Cash | select | aria-label={t('Period&#124;अवधि&#124;कालावधी&#124;Period')} · value={n} · onChange={(e) => period(+e.target.value)} |
| [327](../../saathi-react/src/Home.jsx#L327) | Payment | button | aria-label={t(labels.details)} · onClick={() => go('loans')} · className="round" |
| [353](../../saathi-react/src/Home.jsx#L353) | Payment | button | onClick={() => go('loans', 'plan')} · className="btn white" · {t('Plan my EMI&#124;किस्त की योजना बनाएँ&#124;हप्त्याचे नियोजन करा&#124;EMI plan karo')} |
| [400](../../saathi-react/src/Home.jsx#L400) | Home | button | onClick={() => openChat()} · className="askbar" |
| [422](../../saathi-react/src/Home.jsx#L422) | Home | button | onClick={() => go(view, id)} · key={i} · className="paper tile" |

## React · Loans

[saathi-react/src/Loans.jsx](../../saathi-react/src/Loans.jsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [63](../../saathi-react/src/Loans.jsx#L63) | Quiz | button | onClick={() => { const next = [...answers] next[i] = j set(next) }} · key={j} · disabled={result} · aria-pressed={answers[i] === j} |
| [93](../../saathi-react/src/Loans.jsx#L93) | Quiz | Action | onClick={() => { if (!result) show(true) else if (correct) close() else { show(false) set([]) }  · disabled={answers[0] == null &#124;&#124; answers[1] == null} · {t(
            !result
              ? 'Check answers&#124;जवाब जाँचें&#124;उत्तरे तपासा&#124;Jawab dekho'
    |
| [152](../../saathi-react/src/Loans.jsx#L152) | Loans | button | onClick={() => go('loans')} · aria-pressed={!edit} · {t(terms)} |
| [155](../../saathi-react/src/Loans.jsx#L155) | Loans | button | onClick={() => go('loans', 'plan')} · aria-pressed={edit} · {t(labels.scenario)} |
| [169](../../saathi-react/src/Loans.jsx#L169) | Loans | Listen | text={summary} |
| [187](../../saathi-react/src/Loans.jsx#L187) | Loans | Action | onClick={() => open('quiz')} · secondary · {t(quiz)} |
| [209](../../saathi-react/src/Loans.jsx#L209) | Loans | Action | onClick={() => go('loans', 'plan')} · arrow · {t(labels.scenario)} |
| [221](../../saathi-react/src/Loans.jsx#L221) | Loans | button | aria-label={t('Reset&#124;फिर से&#124;पूर्ववत&#124;Reset')} · onClick={() => set(defaultPlan)} · className="iconbtn" |
| [230](../../saathi-react/src/Loans.jsx#L230) | Loans | button | onClick={() => set({ ...plan, extra: 1200 })} · {t('₹1,200 extra cost&#124;₹1,200 अतिरिक्त खर्च&#124;₹1,200 जादा खर्च&#124;₹1,200 aur kharcha')} |
| [233](../../saathi-react/src/Loans.jsx#L233) | Loans | button | onClick={() => set({ ...plan, days: Math.max(0, Number(plan.days) - 2) })} · {t('2 fewer workdays&#124;2 दिन कम काम&#124;2 दिवस कमी काम&#124;2 din kam')} |
| [237](../../saathi-react/src/Loans.jsx#L237) | Loans | button | onClick={() => set({ ...plan, daily: avg(income, n), cost: avg(expenses, n) })} · key={n} · {t('#-day average&#124;# दिन का औसत&#124;# दिवसांची सरासरी&#124;# din ka average').replace('#', n)} |
| [253](../../saathi-react/src/Loans.jsx#L253) | Loans | input | value={plan[key]} · onChange={(e) => { if (/^\d{0,7}$/.test(e.target.value)) set({ ...plan, [key]: e.target.value }) · inputMode="numeric" |
| [262](../../saathi-react/src/Loans.jsx#L262) | Loans | input | type="range" · aria-label={t(s)} · value={Math.min(max, +plan[key])} · onChange={(e) => set({ ...plan, [key]: +e.target.value })} |
| [294](../../saathi-react/src/Loans.jsx#L294) | Loans | button | onClick={() => open('review')} · className="btn white" · disabled={!valid} · {t('Review this plan&#124;योजना जाँचें&#124;योजना तपासा&#124;Plan dekho')} |
| [337](../../saathi-react/src/Loans.jsx#L337) | Loans | Action | onClick={() => { save('loans', plan, 'saved') go('home') notify(t(labels.saved)) }} · {t('Save plan&#124;योजना सहेजें&#124;योजना जतन करा&#124;Plan save karo')} |

## React · core

[saathi-react/src/core.jsx](../../saathi-react/src/core.jsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [155](../../saathi-react/src/core.jsx#L155) | Modal | Dialog | onOpenChange={(v) => { if (!v) close() }} · open |
| [175](../../saathi-react/src/core.jsx#L175) | Action | button | type="button" · onClick={onClick} · className={secondary ? 'btn second' : 'btn primary'} · {...rest} |
| [185](../../saathi-react/src/core.jsx#L185) | Listen | button | type="button" · aria-label={t('Listen&#124;सुनें&#124;ऐका&#124;Suno')} · onClick={() => { const warn = () => notify(t('Audio unavailable&#124;आवाज़ उपलब्ध नहीं है&#124;आवाज उपलब्ध · className="iconbtn" |
| [265](../../saathi-react/src/core.jsx#L265) | MicInput | button | type="button" · title={title} · aria-label={title} · onClick={start} |
| [283](../../saathi-react/src/core.jsx#L283) | VoiceField | Tag | aria-label={label} · value={value} · onChange={(e) => onChange(e.target.value)} · maxLength={900} |
| [291](../../saathi-react/src/core.jsx#L291) | VoiceField | MicInput | onResult={(v) => onChange(v.slice(0, 900))} |

## React · CountUp

[saathi-react/src/ui/CountUp.jsx](../../saathi-react/src/ui/CountUp.jsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [362](../../saathi-react/src/ui/CountUp.jsx#L362) | CountUp | span | onPointerEnter={replayOnHover ? replay : undefined} · className={className} · ref={ref} · style={{ fontVariantNumeric: 'tabular-nums', ...style }} |

## React · MagneticFilters

[saathi-react/src/ui/MagneticFilters.jsx](../../saathi-react/src/ui/MagneticFilters.jsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [54](../../saathi-react/src/ui/MagneticFilters.jsx#L54) | MagneticFilters | motion.button | onClick={() => onSelect(key)} · key={key} · aria-pressed={on} · initial={false} |

## React · dialog

[saathi-react/src/ui/dialog.tsx](../../saathi-react/src/ui/dialog.tsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [14](../../saathi-react/src/ui/dialog.tsx#L14) | DialogTrigger | DialogPrimitive.Trigger | data-slot="dialog-trigger" · {...props} |
| [22](../../saathi-react/src/ui/dialog.tsx#L22) | DialogClose | DialogPrimitive.Close | data-slot="dialog-close" · {...props} |
| [59](../../saathi-react/src/ui/dialog.tsx#L59) | DialogContent | DialogPrimitive.Close | data-slot="dialog-close" · className="absolute top-4 right-4 rounded-xs opacity-70 ring-offset-background transition-opacit |

## React · switch

[saathi-react/src/ui/switch.tsx](../../saathi-react/src/ui/switch.tsx)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [73](../../saathi-react/src/ui/switch.tsx#L73) | Switch | SwitchPrimitive.Root | aria-label={props['aria-label'] ?? label} · onCheckedChange={(next) => { if (checked === undefined) setInternal(next) onCheckedChange?.(next · onPointerDown={(event) => { onPointerDown?.(event) if (event.button === 0) setPressed(true) }} · onPointerUp={(event) => { onPointerUp?.(event) if (pressed && !props.disabled) releasedAt.curren |

## Root · main

[lib/main.dart](../../lib/main.dart)

| Line | Owner | Control | Label, state or handler excerpt |
|---:|---|---|---|
| [116](../../lib/main.dart#L116) | _MyHomePageState.build | FloatingActionButton | tooltip: 'Increment' · onPressed: _incrementCounter · child: const Icon(Icons.add) |
