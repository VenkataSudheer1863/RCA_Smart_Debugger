/**
 * Simple diff highlighting utility
 * Compares two code snippets and highlights differences
 */

export function generateDiff(existingCode, suggestedCode) {
  if (!existingCode || !suggestedCode) {
    return { existing: existingCode, suggested: suggestedCode };
  }

  const existingLines = existingCode.split('\n');
  const suggestedLines = suggestedCode.split('\n');
  
  // Simple line-by-line comparison
  const maxLines = Math.max(existingLines.length, suggestedLines.length);
  
  const existingHighlighted = [];
  const suggestedHighlighted = [];
  
  for (let i = 0; i < maxLines; i++) {
    const existingLine = existingLines[i] || '';
    const suggestedLine = suggestedLines[i] || '';
    
    if (existingLine === suggestedLine) {
      // Lines are the same
      existingHighlighted.push({ type: 'unchanged', content: existingLine, lineNum: i + 1 });
      suggestedHighlighted.push({ type: 'unchanged', content: suggestedLine, lineNum: i + 1 });
    } else if (!existingLine && suggestedLine) {
      // Line added in suggested
      existingHighlighted.push({ type: 'empty', content: '', lineNum: i + 1 });
      suggestedHighlighted.push({ type: 'added', content: suggestedLine, lineNum: i + 1 });
    } else if (existingLine && !suggestedLine) {
      // Line removed in suggested
      existingHighlighted.push({ type: 'removed', content: existingLine, lineNum: i + 1 });
      suggestedHighlighted.push({ type: 'empty', content: '', lineNum: i + 1 });
    } else {
      // Lines are different
      existingHighlighted.push({ type: 'modified', content: existingLine, lineNum: i + 1 });
      suggestedHighlighted.push({ type: 'modified', content: suggestedLine, lineNum: i + 1 });
    }
  }
  
  return { existing: existingHighlighted, suggested: suggestedHighlighted };
}
