// Explainer copy for each metric. Tone (AGENTS.md): explain what the figure is,
// why it matters, and what it doesn't tell you. No advocacy, no unsourced figures.
export const EXPLAINERS = {
  hashrate: {
    title: "What is hashrate?",
    body: "Hashrate is the total computing power miners are pointing at Bitcoin, measured in guesses per second. Miners race to find a valid block by trial and error; the more guesses the network makes, the more expensive it would be for anyone to overpower it and rewrite recent history. A higher hashrate means more security, and also more electricity used. This figure is an estimate: no one counts machines directly, so it is inferred from how quickly blocks are being found.",
  },
  difficulty: {
    title: "How does difficulty work?",
    body: "Difficulty sets how hard it is to find a valid block. Every 2,016 blocks (about two weeks), every node recalculates it from how long those blocks actually took, aiming for one block every ten minutes on average. If blocks came faster, difficulty rises; if slower, it falls. Each adjustment is limited to a factor of four in either direction. No person or company decides it: each node runs the same rule on the same public data.",
  },
  adjustment: {
    title: "Why does the next adjustment matter?",
    body: "This is a running estimate of the next difficulty change, based on how fast blocks have arrived since the last one. Positive means blocks have been coming faster than every ten minutes, usually because more mining power joined; negative means slower. It shifts as blocks arrive and only becomes final at the end of the 2,016-block period. It's a window into whether mining capacity is growing or shrinking right now.",
  },
  height: {
    title: "Why can’t history be rewritten?",
    body: "Block height is the number of blocks added since Bitcoin started in 2009. Each block includes a fingerprint (hash) of the one before it, so changing an old transaction would break every block after it. To make the change stick, someone would have to redo the work for all those blocks and then outpace the rest of the network. That's possible in principle for whoever controls most of the hashrate, but the cost grows with every block added on top, which is why older transactions are treated as settled.",
  },
  nodes: {
    title: "What is a node?",
    body: "A node is a computer running Bitcoin software that keeps a copy of the ledger and checks every block and transaction against the rules itself. If a block breaks the rules, the node rejects it, whoever produced it. This count covers only nodes that accept incoming connections and can be reached by the crawler (Bitnodes). Many more run privately and aren't counted, so treat it as a floor, not a total.",
  },
  supply: {
    title: "Why is the supply fixed?",
    body: "New bitcoin are created only as a reward to the miner of each block. That reward halves every 210,000 blocks (roughly every four years), so issuance shrinks over time and stops around the year 2140, just under 21 million coins in total. The limit is part of the rules every node enforces; changing it would require most of the network to adopt different software. Some issued coins are known to be lost for good, so the amount actually usable is lower than this figure.",
  },
}
