import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../core/storage/local_prefs.dart';
import '../features/cases/saved_cases.dart';
import 'speech_controls.dart';
import 'voice_api.dart';

class CaseCoach extends ConsumerStatefulWidget {
  const CaseCoach(this.kind,this.id,this.revision,{super.key,this.income=false,this.enabled=true});
  final String kind,id;
  final int revision;
  final bool income,enabled;
  @override
  ConsumerState<CaseCoach> createState()=>_CaseCoachState();
}

class _CaseCoachState extends ConsumerState<CaseCoach>{
  String style='plain',language='';
  Map? response;
  bool busy=false,failed=false;
  int generation=0;

  @override
  void didUpdateWidget(CaseCoach old){
    super.didUpdateWidget(old);
    if(old.id!=widget.id||old.kind!=widget.kind||old.revision!=widget.revision){
      generation++;
      busy=false;
      failed=false;
      response=null;
    }
  }

  Future<void> ask(String intent,String lang)async{
    final token=++generation;
    setState((){busy=true;failed=false;response=null;language=lang;});
    try{
      final r=await VoiceApi.call('/coaching/${widget.kind}/${widget.id}',body:{
        'language':lang,'revision':widget.revision,'intent':intent,'style':style,
      });
      if(!mounted||token!=generation)return;
      if(r['revision']!=widget.revision)throw StateError('Stale guidance');
      response=r;
    }catch(_){
      if(mounted&&token==generation)failed=true;
    }finally{
      if(mounted&&token==generation)setState(()=>busy=false);
    }
  }

  @override
  Widget build(BuildContext context){
    final lang=ref.watch(languageProvider).code;
    String t(String en,String hi,String hg,String mr)=>switch(lang){
      'hi'=>hi,'hinglish'=>hg,'mr'=>mr,_=>en};
    String money(dynamic n)=>n==null?t('Unknown','अज्ञात','Pata nahi','अज्ञात'):'₹${(n/100).toStringAsFixed(2)}';
    final locked=busy||!widget.enabled;
    final r=language==lang?response:null;
    final d=r?['data'];
    final lines=<String>[
      if(d?['text']!=null)d['text'],
      if(d?['title']!=null)...[
        d['title'],'1930 • cybercrime.gov.in',
        for(final s in d['urgent_steps'])s,
      ],
      if(d?['total']!=null)...[
        if(d['text']==null)...[
          "${t('Total repayment','कुल भुगतान','Total repayment','एकूण परतफेड')} • ${money(d['total'])}",
          "${t('First EMI','पहली किस्त','Pehli EMI','पहिला हप्ता')} • ${d['due']}",
        ],
        d['source'],
      ],
      if(d?['state']!=null)caseLabel(context,d['state']),
      if(d?['reference']!=null)d['reference'],
      if(d?['as_of']!=null)...[
        "${d['as_of']} • ${d['source']=='synthetic_sample'?t('Sample','उदाहरण','Sample','नमुना'):t('Demo','डेमो','Demo','डेमो')}",
        "${t('Daily income (7 / 30 days)','दैनिक आय (7 / 30 दिन)','Roz ki kamai (7 / 30 din)','दैनिक उत्पन्न (7 / 30 दिवस)')} • ${money(d['last7'])} / ${money(d['last30'])}",
        "${t('30-day expenses','30 दिन का खर्च','30 din ka kharcha','30 दिवसांचा खर्च')} • ${money(d['expenses'])}",
      ],
      if(d?['missing']!=null)"${t('Missing details','बाकी जानकारी','Baaki details','उरलेले तपशील')} • ${d['missing'].length}",
      if(d?['remaining']!=null)"${t('Missing details','बाकी जानकारी','Baaki details','उरलेले तपशील')} • ${d['remaining']}",
    ];
    return Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(
      crossAxisAlignment:CrossAxisAlignment.start,children:[
        Wrap(spacing:8,crossAxisAlignment:WrapCrossAlignment.center,children:[
          TextButton.icon(icon:const Icon(Icons.lightbulb_outline),
            onPressed:locked?null:()=>ask('next',lang),
            label:Text(widget.kind=='claim'?t('Claim status','दावे की स्थिति','Claim status','दाव्याची स्थिती'):
              t('Help me understand','समझने में मदद करें','Samjha do','समजावून सांगा'))),
          if(widget.kind!='claim')PopupMenuButton<String>(
            enabled:!locked,icon:const Icon(Icons.tune),
            onSelected:(v){style=v;ask('next',lang);},
            itemBuilder:(_)=>[
              PopupMenuItem(value:'plain',child:Text(t('Simple','सरल','Simple','सोपे'))),
              PopupMenuItem(value:'short',child:Text(t('Brief','संक्षेप','Short mein','थोडक्यात'))),
              PopupMenuItem(value:'step by step',child:Text(t('Step by step','चरणों में','Step by step','टप्प्याटप्प्याने'))),
            ]),
          if(widget.income)TextButton(onPressed:locked?null:()=>ask('income',lang),
            child:Text(t('Income trend','आय का रुझान','Kamai ka trend','उत्पन्नाचा कल'))),
          if(widget.kind!='claim')TextButton(onPressed:locked?null:()=>ask('status',lang),
            child:Text(t('Status','स्थिति','Status','स्थिती'))),
        ]),
        if(busy)const LinearProgressIndicator(),
        if(failed&&language==lang)Text(t('Refresh the case and retry.','केस फिर खोलें।','Case refresh karein.','प्रकरण पुन्हा उघडा.')),
        if(lines.isNotEmpty)...[
          SelectableText(lines.join('\n')),
          ListenButton(text:lines.join('\n'),enabled:!locked),
        ],
      ])));
  }
}
