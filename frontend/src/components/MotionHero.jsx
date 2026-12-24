import { useEffect, useRef } from "react";
import landscape from "../assets/briefing-landscape.mp4";

export default function MotionHero({as: Tag="div", className, children, motion}) {
  const video = useRef(null);

  useEffect(() => {
    const film = video.current;
    const preference = matchMedia("(prefers-reduced-motion: reduce)");
    let visible = false;

    function syncPlayback() {
      const play = visible && !document.hidden && (motion ?? !preference.matches);
      film.closest(".motion-hero").classList.toggle("motion-active", play);
      if (play) {
        film.play().catch(() => {
          // A page becoming hidden can interrupt a pending play request.
        });
      } else {
        film.pause();
      }
    }

    const observer = new IntersectionObserver(entries => {
      visible = entries.at(-1).isIntersecting;
      syncPlayback();
    });
    observer.observe(film);
    preference.addEventListener("change", syncPlayback);
    document.addEventListener("visibilitychange", syncPlayback);
    return () => {
      observer.disconnect();
      preference.removeEventListener("change", syncPlayback);
      document.removeEventListener("visibilitychange", syncPlayback);
      film.pause();
    };
  }, [motion]);

  return <Tag className={className+" motion-hero"}>
    <div className="hero-film" aria-hidden="true">
      <video ref={video} muted loop playsInline preload="metadata" src={landscape}/>
    </div>
    {children}
  </Tag>;
}
