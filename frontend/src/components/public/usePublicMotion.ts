import { useEffect } from "react";
import { PUBLIC_MOTION, PUBLIC_MOTION_EASE } from "./motionTokens";

type Options = {
  enabled: boolean;
  key: string;
};

export const usePublicMotion = ({ enabled, key }: Options) => {
  useEffect(() => {
    if (!enabled || typeof IntersectionObserver === "undefined" || !Element.prototype.animate) return;

    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (preference.matches) return;

    const animations: Animation[] = [];
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(({ target, isIntersecting }) => {
        if (!isIntersecting) return;
        observer.unobserve(target);

        const elements = target.matches('[data-reveal="stagger"]')
          ? Array.from(target.querySelectorAll("[data-reveal-item]"))
          : [target];
        elements.forEach((element, index) => {
          animations.push(element.animate(
            [{ opacity: 0, transform: "translateY(18px)" }, { opacity: 1, transform: "none" }],
            {
              duration: PUBLIC_MOTION.sectionReveal * 1_000,
              easing: PUBLIC_MOTION_EASE,
              delay: Math.min(index, 5) * 90,
              fill: "backwards",
            },
          ));
        });
      });
    }, { rootMargin: "0px 0px 64px" });

    // Keep content already in view visible during startup and browser back/forward navigation.
    document.querySelectorAll('[data-reveal="fade-up"], [data-reveal="stagger"]').forEach((element) => {
      if (element.getBoundingClientRect().top > window.innerHeight + 64) observer.observe(element);
    });

    const stopMotion = () => {
      observer.disconnect();
      animations.forEach((animation) => animation.cancel());
    };
    preference.addEventListener("change", stopMotion);
    return () => {
      preference.removeEventListener("change", stopMotion);
      stopMotion();
    };
  }, [enabled, key]);
};
