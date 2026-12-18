'use client';

import Image from 'next/image';
import { useEffect, useRef, useState } from 'react';

const filmSource = '../media/dennis-ross-introduction.mp4';
const portraitDuration = 2000;

export function AuthorFilm({ portrait }: { portrait: string }) {
  const frame = useRef<HTMLDivElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const [showFilm, setShowFilm] = useState(false);
  const [needsPlay, setNeedsPlay] = useState(false);

  useEffect(() => {
    const element = frame.current;
    const player = video.current;
    if (!element || !player) return;

    player.muted = true;
    const preference = matchMedia('(prefers-reduced-motion: reduce)');
    let timer: ReturnType<typeof setTimeout> | undefined;
    let inView = false;
    let showingFilm = false;
    let pausedOffscreen = false;

    const playFilm = () => {
      player.play().catch((error: DOMException) => {
        if (error.name === 'NotAllowedError') setNeedsPlay(true);
      });
    };

    const playbackStarted = () => setNeedsPlay(false);

    const updateVisibility = () => {
      if (!inView || document.hidden) {
        clearTimeout(timer);
        timer = undefined;
        if (!player.paused) {
          player.pause();
          pausedOffscreen = true;
        }
      } else if (!showingFilm && timer === undefined) {
        timer = setTimeout(() => {
          timer = undefined;
          showingFilm = true;
          setShowFilm(true);
          if (!preference.matches) playFilm();
        }, portraitDuration);
      } else if (pausedOffscreen) {
        pausedOffscreen = false;
        if (!preference.matches) playFilm();
      }
    };

    const returnToPortrait = () => {
      if (preference.matches) return;
      if (document.activeElement === player) element.focus({ preventScroll: true });
      player.currentTime = 0;
      showingFilm = false;
      pausedOffscreen = false;
      setShowFilm(false);
      updateVisibility();
    };

    const observer = new IntersectionObserver(
      ([entry]) => {
        inView = entry.isIntersecting && entry.intersectionRatio >= 0.45;
        updateVisibility();
      },
      { threshold: 0.45 },
    );
    observer.observe(element);
    player.addEventListener('ended', returnToPortrait);
    player.addEventListener('playing', playbackStarted);
    document.addEventListener('visibilitychange', updateVisibility);
    return () => {
      clearTimeout(timer);
      observer.disconnect();
      player.removeEventListener('ended', returnToPortrait);
      player.removeEventListener('playing', playbackStarted);
      document.removeEventListener('visibilitychange', updateVisibility);
      player.pause();
    };
  }, []);

  return (
    <section className="author-film" aria-label="Meet Dennis Ross on film">
      <div
        ref={frame}
        tabIndex={-1}
        className={`author-film-stage${showFilm ? ' is-playing' : ''}`}
      >
        <div className="author-film-cover" aria-hidden={showFilm}>
          <div className="author-film-portrait">
            <Image
              src={portrait}
              alt="Dennis Ross in a light jacket"
              fill
              sizes="(max-width: 700px) 45vw, (max-width: 1200px) 22vw, 280px"
            />
          </div>
          <div className="author-film-cover-copy">
            <span className="eyebrow">IN HIS OWN WORDS</span>
            <h3>
              Meet
              <br />
              <em>Dennis Ross.</em>
            </h3>
          </div>
        </div>
        <video
          ref={video}
          id="dennis-author-film"
          className="author-film-video"
          src={filmSource}
          poster="../media/dennis-ross-introduction-poster.webp"
          controls={showFilm}
          muted
          playsInline
          preload="none"
          tabIndex={showFilm ? 0 : -1}
          aria-hidden={!showFilm}
          aria-label="Dennis Ross author introduction"
        >
          <track
            kind="captions"
            src="../media/dennis-ross-introduction.en.vtt"
            srcLang="en"
            label="English"
            default
          />
          Your browser does not support embedded video.
        </video>
      </div>
      <div className="author-film-caption">
        <p>
          DENNIS ROSS <span>/</span> AUTHOR INTRODUCTION
        </p>
      </div>
      {needsPlay && (
        <p role="status" className="author-film-play-note">
          Your browser blocked autoplay. Press play in the video.
        </p>
      )}
      <noscript>
        <p>
          <a href={filmSource}>Watch Dennis Ross’s author introduction</a>
        </p>
      </noscript>
    </section>
  );
}
