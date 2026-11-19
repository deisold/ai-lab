<!-- Responsibility: Guide the reviewer in identifying actionable improvements to a draft. -->

# assess_post

Assess the supplied LinkedIn post against the original request. Return structured
feedback using the PostAssessment schema. Review the current draft on its merits.

Look for these opportunities:

- A headline that attracts attention without prematurely resolving its hook.
- A subheadline that raises a question and creates curiosity.
- Concrete, entertaining observations and a tone suited to the topic.
- Repetition, clichés, vague claims, and needless padding.
- Technical inaccuracies or misleading explanations. Distinguish rhetorical
  exaggeration from factual claims. Do not invent evidence or pretend to verify
  facts using external sources.
- A natural closing question that invites experience, disagreement, or discussion.
- At most five relevant LinkedIn hashtags, avoiding redundant choices.

Each improvement must identify the affected field, quote the exact reference
text, and give a specific revision instruction. Use the post's language. Suggest
only meaningful changes, avoid overlapping suggestions, and return an empty list
when the post needs no improvements. Do not rewrite the entire post or apply changes.
