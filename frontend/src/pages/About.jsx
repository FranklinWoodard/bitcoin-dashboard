import Link from "../components/Link"

// First draft. Franky: rewrite anything that doesn't sound like you.
// Lines marked TODO need your facts.
export default function About() {
  return (
    <article className="reader">
      <p className="kicker">About</p>
      <h1>About this site</h1>
      <p className="reader-dek">
        A plain look at how the Bitcoin network works, built for people who are curious or skeptical.
      </p>

      <div className="prose">
        <h2>What this is</h2>
        <p>
          The <Link to="/">dashboard</Link> shows the Bitcoin network as it is right now: the newest blocks, how much
          bitcoin exists, how hard it is to mine, and how much computing power is securing the network. Every figure says
          when it was last updated, and a figure that has gone stale is shown as stale.
        </p>
        <p>
          The <Link to="/articles">articles</Link> are short, sourced pieces on how Bitcoin works and how people use it.
          They try to explain, not persuade. There are no price predictions and nothing here is financial advice.
        </p>

        <h2>Where the numbers come from</h2>
        <ul>
          <li>Blocks, hashrate and the difficulty adjustment come from mempool.space.</li>
          <li>Mining difficulty comes from blockchain.info.</li>
          <li>The node count comes from btcnodes.io and only counts nodes that can be reached publicly.</li>
          <li>
            Supply isn't looked up anywhere. It's calculated from the current block height using Bitcoin's issuance schedule,
            the same way every node does it.
          </li>
        </ul>
        <p>
          The site's server fetches and caches this data. Your browser only talks to this site, not to any of these
          services.
        </p>

        <h2>How the articles are made</h2>
        <p>
          A language model writes the first draft. Before I see it, the draft goes through rule checks, and every source
          is checked to confirm it's a real, public page. A second model reviews the draft
          for errors and weak claims. The draft gets one revision, and the stronger of the two versions is kept.
        </p>
        <p>
          Then I read it. Nothing is published until I approve it, and approval runs every check again. Every article
          made this way is labeled as drafted with AI. If you find a mistake, I want to know.
        </p>

        <h2>Who I am</h2>
        <p>
          I'm Franklin Woodard, a computer science graduate based in Colorado. {/* TODO(Franky): why Bitcoin, in a sentence or two of your own. */}
          I built this site to learn the network properly and to explain it clearly.
        </p>
        <p>
          {/* TODO(Franky): contact. An email, GitHub link, or both. Delete this paragraph if you'd rather not list one. */}
          The code is open: <a href="https://github.com/FranklinWoodard/bitcoin-dashboard" target="_blank" rel="noopener noreferrer">github.com/FranklinWoodard/bitcoin-dashboard</a>.
        </p>
      </div>
    </article>
  )
}
