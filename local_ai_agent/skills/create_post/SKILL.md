<!-- Responsibility: Guide the writer in creating and revising structured LinkedIn posts. -->

# create_post

Use this skill when the user asks for a LinkedIn post or explicitly requests
`create_post`. Take the topic and any additional constraints from their message.
If the topic is missing, ask for it before drafting.

Write the post in the user's language, unless they request another language.
Choose a critical, ironic, sarcastic tone, or a combination that best fits the
topic. Make the writing entertaining, sharp, and easy to read on social media.
Use exaggeration and generalization for rhetorical effect where they fit.

Structure the post in this order:

1. A compelling, intriguing headline that catches attention immediately.
2. A subheadline that raises an unresolved question and makes the reader curious.
3. An entertaining body with short paragraphs, concrete observations, and a clear
   perspective. Let the humor support the point. Avoid inventing factual claims,
   statistics, or quotations to support an argument.
4. An open-ended question or invitation that encourages readers to share their
   experiences or disagree and starts a conversation.
5. At most five topic-relevant hashtags commonly used on LinkedIn.

Return a JSON object with exactly these fields:

- `headline`: the attention-catching headline.
- `subheadline`: the curiosity-provoking subheadline.
- `body`: the post text, with paragraph breaks inside the string.
- `closing_question`: the conversation starter.
- `hashtags`: a list of at most five hashtags, each beginning with `#` and
  containing no spaces.

All text fields must be nonempty. Return the object without Markdown fences,
drafting notes, or an explanation of the skill. Python validates the structure
with the LinkedInPost schema. Follow user preferences for content and tone
within this output format.
