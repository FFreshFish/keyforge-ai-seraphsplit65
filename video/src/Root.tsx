import React from 'react';
import { Composition } from 'remotion';
import { KeyForgeShowcase } from './KeyForgeShowcase';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="KeyForgeShowcase"
      component={KeyForgeShowcase}
      durationInFrames={1320}
      fps={30}
      width={1920}
      height={1080}
      defaultProps={{
        hashtag: '#嘉立创EDA AI生态热身赛',
        productName: 'WingSplit-65 Crispy Wing'
      }}
    />
  );
};
