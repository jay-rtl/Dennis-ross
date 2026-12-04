import Image from 'next/image';

export function AuthorPhotograph() {
  return (
    <section
      className="container author-photograph"
      aria-labelledby="author-photograph-title"
      style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 20rem), 1fr))',
        gap: 'clamp(2rem, 5vw, 5rem)',
        alignItems: 'center',
        paddingBlock: 'var(--space)',
        borderTop: '1px solid var(--line)',
      }}
    >
      <div>
        <span className="eyebrow" style={{ color: 'var(--gold-dark)', fontSize: '0.875rem' }}>
          BEYOND THE PAGE
        </span>
        <h2 id="author-photograph-title" style={{ marginTop: '1.25rem' }}>
          A moment
          <br />
          <em>by the sea.</em>
        </h2>
      </div>
      <figure style={{ margin: 0, width: '100%', maxWidth: 584, justifySelf: 'center' }}>
        <Image
          src="/media/dennis-ross-by-the-sea.webp"
          alt="Dennis Ross and a companion standing beside the ocean."
          width={584}
          height={390}
          loading="lazy"
          unoptimized
          style={{ display: 'block', width: '100%', height: 'auto' }}
        />
        <figcaption style={{ marginTop: '0.875rem', fontSize: '0.875rem', color: 'var(--muted)' }}>
          Dennis Ross by the sea.
        </figcaption>
      </figure>
    </section>
  );
}
