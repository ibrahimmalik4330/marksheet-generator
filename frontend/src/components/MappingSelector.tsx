/**
 * MappingSelector component for choosing mapping version.
 *
 * Fetches available versions from the backend and displays a dropdown.
 */

import React from "react";

interface MappingSelectorProps {
  /** Currently selected mapping version */
  selectedVersion: string;
  /** Available mapping versions */
  versions: string[];
  /** Whether versions are loading */
  isLoading: boolean;
  /** Callback when version selection changes */
  onVersionChange: (version: string) => void;
}

export const MappingSelector: React.FC<MappingSelectorProps> = ({
  selectedVersion,
  versions,
  isLoading,
  onVersionChange,
}: MappingSelectorProps) => {
  return (
    <div className="select-wrapper">
      <label htmlFor="mapping-version">
        Mapping Version
        <span
          style={{
            fontWeight: "normal",
            color: "#718096",
            marginLeft: "0.5rem",
          }}
        >
          (Optional - defines Excel → PDF field mapping)
        </span>
      </label>
      <select
        id="mapping-version"
        value={selectedVersion}
        onChange={(e) => onVersionChange(e.target.value)}
        disabled={isLoading}
      >
        {isLoading ? (
          <option>Loading versions...</option>
        ) : (
          versions.map((version) => (
            <option key={version} value={version}>
              Version {version}
            </option>
          ))
        )}
      </select>
    </div>
  );
};

export default MappingSelector;
