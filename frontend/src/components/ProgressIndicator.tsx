/**
 * ProgressIndicator component for showing generation progress.
 */

import React from "react";

interface ProgressIndicatorProps {
  /** Progress value (0-100) */
  progress: number;
  /** Status message to display */
  message: string;
}

export const ProgressIndicator: React.FC<ProgressIndicatorProps> = ({
  progress,
  message,
}: ProgressIndicatorProps) => {
  return (
    <div className="progress-wrapper">
      <div className="progress-bar">
        <div className="progress-fill" style={{ width: `${progress}%` }} />
      </div>
      <p className="progress-text">{message}</p>
    </div>
  );
};

export default ProgressIndicator;
