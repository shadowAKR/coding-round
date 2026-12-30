import type { Email } from '../../api/tasks'
import { fullDate } from '../../lib/format'

const frameHead =
  '<!doctype html><meta charset="utf-8"><base target="_blank">' +
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">' +
  '<style>body{font:15px/1.55 system-ui,sans-serif;color:#14213a;margin:0;overflow-wrap:anywhere}</style>'

export function EmailCard({ email }: { email: Email }) {
  return (
    <article className={`rounded-lg border border-line p-4 ${email.author_id ? 'ml-8 bg-teal-soft' : 'bg-white'}`}>
      <header className="mb-2 flex flex-wrap justify-between gap-x-4 text-sm">
        <strong className="font-semibold break-all">{email.from_address}</strong>
        <time className="text-ink/60" dateTime={email.sent_at}>{fullDate(email.sent_at)}</time>
      </header>
      {email.html !== null ? (
        // No allow-scripts and no allow-same-origin: code in an email cannot run or reach the app
        <iframe
          title={`Email from ${email.from_address}`}
          sandbox="allow-popups allow-popups-to-escape-sandbox"
          srcDoc={frameHead + email.html}
          className="h-56 w-full resize-y"
        />
      ) : (
        <p className="text-[15px] leading-relaxed break-words whitespace-pre-wrap">{email.text}</p>
      )}
    </article>
  )
}
