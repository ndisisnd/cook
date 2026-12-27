/** Hands a mail to the mail service. */
export const mailer = {
  async send({ to, subject, text }) {
    const res = await fetch(process.env.MAIL_URL ?? 'http://localhost:8025/send', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ to, subject, text }),
    });
    if (!res.ok) throw new Error(`The mail service answered ${res.status}`);
  },
};
