/**
 * StatusMessage component for displaying success, error, or warning messages.
 */

import React from "react";
import { ValidationErrorDetail } from "../api";

type StatusType = "success" | "error" | "warning";

interface StatusMessageProps {
  /** Type of status message */
  type: StatusType;
  /** Main message text */
  message: string;
  /** Optional list of detailed errors/warnings */
  details?: ValidationErrorDetail[];
}

export const StatusMessage: React.FC<StatusMessageProps> = ({
  type,
  message,
  details,
}) => {
  return (
    <div className={`status ${type}`}>
      <h3>
        {type === "success" && "✓ "}
        {type === "error" && "✗ "}
        {type === "warning" && "⚠ "}
        {message}
      </h3>

      {details && details.length > 0 && (
        <ul>
          {details.map((detail, index) => (
            <li key={index}>
              Row {detail.row}: {detail.message}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export default StatusMessage;
