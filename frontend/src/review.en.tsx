import type {ReactNode} from 'react'
export type Operation = {kind:string; employer:string; date:string; days?:number; rate_inr?:number; amount_inr?:number}
type Reason = {code:string; rate_inr?:number; days?:number; amount_inr?:number; receipts_inr?:number}
export type ReviewTurn = {state:string;reply_text:string;confirmation_stage?:string;confirmation_context?:{identity_status?:string;reasons:Reason[];replaced:boolean};ops_preview?:Operation[];balance_snapshot?:{name:string;days_total:number;earned:number;received:number;balance_inr:number}[]}
const money=(n:number)=>!Number.isFinite(n)?'Unavailable':new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:0}).format(n)
export function displayDate(value:string, language:'en'|'hi'):string {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return value
  const date=new Date(`${value}T00:00:00Z`)
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0,10)!==value) return value
  return new Intl.DateTimeFormat(language==='hi'?'hi-IN':'en-GB',{weekday:'short',day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}).format(date)
}
const labels={
  en:{employer:'Employer',date:'Date',work:'Work done',payment:'Payment received',advance:'Advance received',other:'Entry',days:'Days worked',rate:'Daily rate',amount:'Amount'},
  hi:{employer:'मालिक',date:'तारीख',work:'किया गया काम',payment:'पैसे मिले',advance:'एडवांस मिला',other:'एंट्री',days:'काम के दिन',rate:'दिहाड़ी',amount:'रकम'},
}
export function OperationFields({ops,language}:{ops:Operation[];language:'en'|'hi'}):ReactNode {
  const s=labels[language]
  return ops.map((op,i)=>{
    const kind=op.kind==='WORK'?s.work:op.kind==='PAYMENT'?s.payment:op.kind==='ADVANCE'?s.advance:s.other
    const amount=money(op.kind==='WORK'?Number(op.days)*Number(op.rate_inr):Number(op.amount_inr))
    return <div className="review-entry" key={i}><h4><span>{i+1} / {ops.length} · {kind}</span><strong>{amount}</strong></h4><dl className="review-fields"><div><dt>{s.employer}</dt><dd className="review-employer">{op.employer}</dd></div><div><dt>{s.date}</dt><dd><time dateTime={op.date}>{displayDate(op.date,language)}</time></dd></div><div><dt>{s.other}</dt><dd>{kind}</dd></div>{op.kind==='WORK'&&<><div><dt>{s.days}</dt><dd>{op.days}</dd></div><div><dt>{s.rate}</dt><dd>{money(op.rate_inr!)}</dd></div></>}<div><dt>{s.amount}</dt><dd className="review-amount">{amount}</dd></div></dl></div>
  })
}
const fixed:Record<string,string>={
  'समझ नहीं आया, फिर से बोलिए।':'I could not understand. Please speak again in Hindi.',
  'थोड़ी देर बाद फिर कोशिश करें।':'Please try again shortly.',
  'किसके यहाँ काम किया?':'Who did you work for?', 'दिहाड़ी कितनी थी?':'What was your daily rate?',
  'रकम फिर से बोलिए।':'Please repeat the amount.', 'कितने दिन काम किया?':'How many days did you work?',
  'किसका हिसाब बताऊँ?':'Which employer’s balance would you like?',
  'अभी हिसाब दिनों में लिख सकते हैं। कितने दिन काम किया?':'Work is currently recorded in days. How many days did you work?',
  'यह रिकॉर्डिंग अब उपलब्ध नहीं है। कृपया फिर से बोलिए।':'This recording is no longer available. Please record again.',
}
function reasonText(reason:Reason):string {
  switch(reason.code){
    case 'rate_out_of_bounds':return `Daily rate ${money(Number(reason.rate_inr))} is outside the usual range.`
    case 'days_out_of_bounds':return `${reason.days} days of work is outside the usual range.`
    case 'payment_exceeds_limit':return `Payment ${money(Number(reason.amount_inr))} exceeds the configured limit.`
    case 'overpayment':return `Receipts of ${money(Number(reason.receipts_inr))} exceed the balance available.`
    default:return 'An unusual value requires review. Check the original warning.'
  }
}
export function EnglishReview({turn}:{turn:ReviewTurn}):ReactNode {
  let message:string
  switch(turn.state){
    case 'COMMITTED': message='Your confirmed change has been recorded.';break
    case 'REJECTED': message='Draft discarded. No entry was saved.';break
    case 'ANSWERED': message=turn.balance_snapshot?.length?'Employer balances':'No wage records to show.';break
    case 'AWAITING_CONFIRM':
      switch(turn.confirmation_stage){
        case 'IDENTITY':message=turn.confirmation_context?.identity_status === 'new_name_question'
          ? `Add new employer: ${turn.ops_preview?.[0]?.employer ?? ''}? This acknowledgement does not save the wage entry.`
          : `Did you mean employer ${turn.ops_preview?.[0]?.employer ?? ''}? This acknowledgement does not save the wage entry.`;break
        case 'PLAUSIBILITY':message='Unusual values detected. Check each warning and the proposed details. A separate final confirmation will follow.';break
        case 'DUPLICATE':message='Possible duplicate: these details may already be recorded. Add them again? A separate final confirmation will follow.';break
        case 'FINAL':message='Check every detail before saving.';break
        case 'VOID':message='Remove this entry? A removal record will be added; the original remains in the history. Check the exact entry below before confirming.';break
        default:message=turn.reply_text.startsWith('यह एंट्री हटाऊँ? ')
          ? 'Remove the selected entry? This will add a removal record to your ledger. Confirm only if this is the entry you intended to remove.'
          : 'A change requires confirmation. Check the original Hindi message below before continuing.'
      } break
    default:message=fixed[turn.reply_text] ?? 'Please check the original Hindi response below. An English equivalent is not available for this message.'
  }
  return <div className="english-review" lang="en"><p>{message}</p>
    {turn.confirmation_context?.replaced && <p className="draft-replaced">The previous draft was not saved. Review this new draft.</p>}
    {turn.confirmation_stage==='PLAUSIBILITY' && <ul>{turn.confirmation_context?.reasons.map((reason,i)=><li key={i}>{reasonText(reason)}</li>)}</ul>}
    {turn.ops_preview && <OperationFields ops={turn.ops_preview} language="en"/>}
    {turn.balance_snapshot?.map((e,i)=><dl className="review-fields" key={i}><div><dt>Employer</dt><dd>{e.name}</dd></div><div><dt>Days worked</dt><dd>{e.days_total}</dd></div><div><dt>Earned</dt><dd>{money(e.earned)}</dd></div><div><dt>Received</dt><dd>{money(e.received)}</dd></div><div><dt>Remaining</dt><dd>{money(e.balance_inr)}</dd></div></dl>)}
    <details><summary>Hindi read-back text (generated)</summary><p lang="hi">{turn.reply_text}</p></details>
  </div>
}
