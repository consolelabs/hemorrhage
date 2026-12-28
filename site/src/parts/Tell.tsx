import { site } from "../site.config"
import { Key } from "../ui/key"

// The field of the Console Labs mail list. The list drops a site it doesn't know.
export function Tell() {
  return (
    <form method="post" action="https://letters.console.so/join" className="relative mt-[clamp(72px,9vw,128px)]">
      <h2 className="flex items-center gap-4 text-xl leading-7 font-bold">
        <img src="./favicon.svg" alt="" width={44} height={44} className="-mx-2" />
        Liked this? We make a new one often.
      </h2>
      <p className="mt-4 text-soft">One mail when the next thing is ready. Nothing else.</p>
      <input type="hidden" name="site" value={site.domain} />
      <div className="sr-only" aria-hidden="true">
        <input name="leave_empty" tabIndex={-1} autoComplete="off" />
      </div>
      <div className="mt-5 flex items-center gap-4 max-sm:flex-col max-sm:items-stretch">
        <label className="sr-only" htmlFor="tell-mail">
          Your mail address
        </label>
        <input
          id="tell-mail"
          type="email"
          name="mail"
          placeholder="your mail"
          autoComplete="email"
          maxLength={254}
          required
          className="h-12 min-w-0 flex-1 rounded-[2px] border border-faint bg-raise px-5 placeholder:text-soft max-sm:flex-none"
        />
        <Key type="submit">Tell me</Key>
      </div>
      <p className="mt-6 text-sm leading-6 text-soft">
        We keep only your mail. Leave with one click.{" "}
        <a className="link" href="https://letters.console.so/privacy">
          What we keep
        </a>
      </p>
    </form>
  )
}
