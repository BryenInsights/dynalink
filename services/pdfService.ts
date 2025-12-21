import { Logger } from '../types';

// Access the global pdfjsLib loaded via CDN in index.html
declare const pdfjsLib: any;

export const extractTextFromPDF = async (
  file: File, 
  onProgress?: (percent: number) => void,
  logger?: Logger
): Promise<string> => {
  try {
    if (logger) logger(`Starting PDF extraction for: ${file.name} (${(file.size / 1024).toFixed(2)} KB)`, 'info');
    
    const arrayBuffer = await file.arrayBuffer();
    const loadingTask = pdfjsLib.getDocument({ data: arrayBuffer });
    const pdf = await loadingTask.promise;
    
    if (logger) logger(`PDF Loaded. Total pages: ${pdf.numPages}`, 'metric');
    
    let fullText = '';
    let totalChars = 0;
    
    for (let i = 1; i <= pdf.numPages; i++) {
      const page = await pdf.getPage(i);
      const textContent = await page.getTextContent();
      const pageText = textContent.items
        .map((item: any) => item.str)
        .join(' ');
        
      const cleanPageText = pageText.replace(/\s+/g, ' ').trim();
      fullText += ` ${cleanPageText}`;
      totalChars += cleanPageText.length;
      
      // Report progress
      if (onProgress) {
        onProgress(Math.round((i / pdf.numPages) * 100));
      }
      
      if (logger && i % 5 === 0) {
        logger(`Parsed page ${i}/${pdf.numPages}. Accumulated ${totalChars} characters.`, 'info');
      }
    }
    
    const finalCleanText = fullText.replace(/\s+/g, ' ').trim();
    if (logger) logger(`Extraction complete. Total Raw Characters: ${finalCleanText.length}`, 'success');
    
    return finalCleanText;
  } catch (error: any) {
    if (logger) logger(`PDF Extraction Error: ${error.message}`, 'warning');
    console.error("PDF Extraction Error:", error);
    throw new Error("Failed to parse PDF. Please try another file.");
  }
};