import Link from 'next/link';
import { PageHeading } from '@/components/editorial';
import { breadcrumbs, JsonLd, seo } from '@/lib/seo';

export const metadata = seo(
  'Cinematic Trailers',
  'Watch the cinematic trailers for The Lethal Elixir and The Perfect Match by Dennis Ross.',
  '/cinematic-trailers',
);

const trailers = [
  {
    id: 'the-lethal-elixir',
    title: 'The Lethal Elixir',
    description: 'A deadly infection. A global conspiracy. A race against time.',
    video: '../media/the-lethal-elixir-trailer.mp4',
    captions: '../media/the-lethal-elixir-trailer.en.vtt',
    poster: '../media/the-lethal-elixir-trailer-poster.webp',
  },
  {
    id: 'the-perfect-match',
    title: 'The Perfect Match',
    video: '../media/the-perfect-match-trailer.mp4',
    captions: '../media/the-perfect-match-trailer.en.vtt',
    poster: '../media/the-perfect-match-trailer-poster.webp',
  },
];

export default function CinematicTrailers() {
  return (
    <>
      <PageHeading
        eyebrow="THE STORIES ON SCREEN"
        title="Cinematic Trailers."
        description="Watch the book trailers for The Lethal Elixir and The Perfect Match."
      />
      <div className="container cinematic-library">
        {trailers.map((trailer) => (
          <section
            key={trailer.id}
            id={trailer.id}
            className="cinematic-feature"
            aria-labelledby={`${trailer.id}-title`}
          >
            <div className="cinematic-feature-heading">
              <div>
                <h2 id={`${trailer.id}-title`}>{trailer.title}</h2>
                {trailer.description && <p>{trailer.description}</p>}
              </div>
              {trailer.id === 'the-lethal-elixir' && (
                <Link href="/books/the-lethal-elixir" className="text-link">
                  About the book
                </Link>
              )}
            </div>
            <div className="cinematic-player">
              <video
                controls
                playsInline
                preload="metadata"
                poster={trailer.poster}
                aria-label={`${trailer.title} cinematic trailer`}
              >
                <source src={trailer.video} type="video/mp4" />
                <track kind="captions" src={trailer.captions} srcLang="en" label="English" />
                <a href={trailer.video}>Watch the {trailer.title} trailer</a>
              </video>
            </div>
          </section>
        ))}
      </div>
      <JsonLd data={breadcrumbs([{ name: 'Cinematic trailers', path: '/cinematic-trailers' }])} />
    </>
  );
}
