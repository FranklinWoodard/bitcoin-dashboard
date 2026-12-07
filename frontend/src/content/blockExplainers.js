// Explainers for the parts of a block shown in the chain strip (AGENTS.md tone:
// what it is, why it matters, what it doesn't tell you).
export const BLOCK_EXPLAINERS = {
  height: {
    title: "Block height",
    body: "The block's position in the chain, counting from the first block in January 2009 (height 0). Each block contains a fingerprint (hash) of the block before it. That link is what makes it a chain: changing an old block would break every fingerprint after it.",
  },
  interval: {
    title: "Time since previous block",
    body: "How long after the previous block this one was found. The network aims for one block every 10 minutes on average, but finding one is like a lottery draw, so gaps from seconds to over an hour are normal. Times are written by the miner and the rules allow some leeway, so a block is occasionally stamped earlier than the one before it.",
  },
  transactions: {
    title: "Transactions",
    body: "How many transactions the block includes. The first is always the miner's own reward (the coinbase transaction). Miners mostly choose the waiting transactions that pay the highest fee for the space they take up.",
  },
  fullness: {
    title: "Fullness",
    body: "How much of the maximum block size this block uses, measured in weight units (limit: 4 million). A full block usually means more transactions were waiting than could fit. A nearly empty block can happen when it's found very shortly after the previous one, before the miner has filled it.",
  },
  pool: {
    title: "Found by",
    body: "The mining pool that found the block, identified from markers pools leave in the reward transaction. Pools combine the computing power of many miners and share the rewards. People track which pools find blocks to see how concentrated mining is; pools that can't be identified show as Unknown.",
  },
  reward: {
    title: "Miner's reward",
    body: "The miner of each block receives newly created coins plus all the fees paid by the block's transactions. The new-coin part halves every 210,000 blocks (roughly every four years) and eventually reaches zero, so over time fees are meant to take over paying for the network's security.",
  },
}
