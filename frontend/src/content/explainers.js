// Explainer copy for each metric. Moved unchanged from the old App.jsx.
// TODO(content): several lines are advocacy rather than explanation, and some
// figures are unsourced ("over 40% renewable"). Rewrite to the AGENTS.md tone.
export const EXPLAINERS = {
  hashrate: {
    title: "What is hashrate?",
    body: "Bitcoin is secured by physics. Every 10 minutes, miners worldwide burn real electricity competing to add the next block of transactions. There are no shortcuts — only raw computation. The energy securing this network rivals the power consumption of entire countries, and over 40% comes from renewable sources. To rewrite Bitcoin's history, an attacker would need to outpace this entire global effort simultaneously. The cost makes it practically impossible. Honesty isn't enforced by law — it's enforced by math."
  },
  difficulty: {
    title: "How does difficulty work?",
    body: "Mining difficulty automatically adjusts every 2,016 blocks (roughly every two weeks) to keep the average time between blocks at about 10 minutes. When more miners join and blocks arrive faster, difficulty rises. When miners leave and blocks slow down, difficulty falls. The network stays predictable no matter how many people are mining."
  },
  adjustment: {
    title: "Why does the next adjustment matter?",
    body: "The upcoming difficulty change shows the network correcting itself in real time. A positive adjustment means hashrate has been rising; a negative one means it has been falling. Either way, the protocol is steering block times back toward 10 minutes. This self-correcting mechanism is one of the clearest signs of a healthy, adaptive system."
  },
  height: {
    title: "Why can't history be rewritten?",
    body: "Every block in Bitcoin's history contains a fingerprint of the block before it. Alter a single past transaction and the fingerprint breaks — invalidating every block that followed, requiring an impossible amount of recomputation to fix. The result: Bitcoin is a permanent, transparent record of truth. No bank can freeze it. No government can quietly edit it. No corporation can reverse it. Hundreds of thousands of blocks. Over 15 years. Zero reversals."
  },
  nodes: {
    title: "What is a node?",
    body: "No company runs Bitcoin. No government controls it. Over 20,000 full nodes — run by individuals around the world who believe in financial sovereignty — each hold a complete copy of every transaction ever made. Every node independently enforces the same rules. There's no headquarters to raid, no CEO to pressure, no server to shut down. The network exists because individuals choose to run it. That's not a bug — it's the point."
  },
  supply: {
    title: "Why is the supply fixed?",
    body: "Bitcoin has a hard cap of 21 million coins. No central bank, government, or company can create more. New coins are issued only as a reward to miners, and that reward halves roughly every four years. The last bitcoin will be mined around the year 2140. The circulating supply you see is the amount that has already been issued; the rest is still locked in the protocol."
  }
}
