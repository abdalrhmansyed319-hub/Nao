import { Composition, continueRender, delayRender, staticFile } from 'remotion';
import { useEffect, useState } from 'react';
import { loadFont as loadMontserrat } from '@remotion/google-fonts/Montserrat';
import { loadFont as loadCairo } from '@remotion/google-fonts/Cairo';
import { loadFont as loadTajawal } from '@remotion/google-fonts/Tajawal';
import { loadFont as loadNunito } from '@remotion/google-fonts/NunitoSans';
import { Episode } from './Episode';
import { CANVAS } from '../src/tokens';
import type { Timeline } from '../src/timeline';

// Fonts: load every weight the style uses (Arabic subset included) before the first frame.
loadMontserrat('normal', { weights: ['700', '800', '900'] });
loadCairo('normal', { weights: ['700', '900'], subsets: ['arabic', 'latin'] });
loadTajawal('normal', { weights: ['400', '700', '800'], subsets: ['arabic', 'latin'] });
loadNunito('normal', { weights: ['400', '700', '800'] });

/** Timeline path is passed with:  npx remotion render ... --props='{"timelineFile":"timeline.json"}' */
export const Root: React.FC = () => {
  const [tl, setTl] = useState<Timeline | null>(null);
  const [handle] = useState(() => delayRender('timeline'));

  useEffect(() => {
    fetch(staticFile('timeline.json'))
      .then((r) => r.json())
      .then((j: Timeline) => { setTl(j); continueRender(handle); });
  }, [handle]);

  if (!tl) return null;
  const { w, h } = CANVAS[tl.meta.orientation];
  return (
    <Composition
      id="Episode"
      component={Episode}
      width={w}
      height={h}
      fps={tl.meta.fps}
      durationInFrames={Math.ceil(tl.meta.duration * tl.meta.fps)}
      defaultProps={{ timeline: tl }}
    />
  );
};
