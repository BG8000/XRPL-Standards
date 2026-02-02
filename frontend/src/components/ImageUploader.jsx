import React, { useState, useCallback } from 'react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Upload, X, Image as ImageIcon, Link, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

const API = process.env.REACT_APP_BACKEND_URL;

const ImageUploader = ({ images, setImages, maxImages = 5 }) => {
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [urlInput, setUrlInput] = useState('');
  const [mode, setMode] = useState('upload'); // 'upload' or 'url'

  const getAuthHeaders = () => {
    const token = localStorage.getItem('xrpl_token');
    return token ? { 'Authorization': `Bearer ${token}` } : {};
  };

  const uploadFiles = async (files) => {
    if (images.length + files.length > maxImages) {
      toast.error(`Maximum ${maxImages} images allowed`);
      return;
    }

    const validFiles = Array.from(files).filter(file => {
      const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
      if (!validTypes.includes(file.type)) {
        toast.error(`${file.name}: Invalid file type`);
        return false;
      }
      if (file.size > 5 * 1024 * 1024) {
        toast.error(`${file.name}: File too large (max 5MB)`);
        return false;
      }
      return true;
    });

    if (validFiles.length === 0) return;

    setIsUploading(true);

    try {
      const formData = new FormData();
      validFiles.forEach(file => formData.append('files', file));

      const response = await fetch(`${API}/api/upload/images`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: formData
      });

      const result = await response.json();

      if (result.success && result.uploaded.length > 0) {
        const newUrls = result.uploaded.map(img => `${API}${img.url}`);
        setImages(prev => [...prev, ...newUrls]);
        toast.success(`${result.uploaded.length} image(s) uploaded!`);
      }

      if (result.errors && result.errors.length > 0) {
        result.errors.forEach(err => toast.error(err));
      }
    } catch (err) {
      console.error('Upload error:', err);
      toast.error('Failed to upload images');
    } finally {
      setIsUploading(false);
    }
  };

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setIsDragging(false);
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      uploadFiles(files);
    }
  }, [images.length]);

  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleFileSelect = (e) => {
    const files = e.target.files;
    if (files.length > 0) {
      uploadFiles(files);
    }
  };

  const addUrlImage = () => {
    if (!urlInput.trim()) return;
    
    if (!urlInput.match(/^https?:\/\/.+/)) {
      toast.error('Please enter a valid URL');
      return;
    }

    if (images.length >= maxImages) {
      toast.error(`Maximum ${maxImages} images allowed`);
      return;
    }

    setImages(prev => [...prev, urlInput.trim()]);
    setUrlInput('');
    toast.success('Image URL added');
  };

  const removeImage = (index) => {
    setImages(prev => prev.filter((_, i) => i !== index));
  };

  return (
    <div className="space-y-4">
      {/* Mode Toggle */}
      <div className="flex gap-2">
        <Button
          type="button"
          variant={mode === 'upload' ? 'default' : 'outline'}
          size="sm"
          onClick={() => setMode('upload')}
          className={mode === 'upload' ? 'bg-primary' : ''}
        >
          <Upload className="w-4 h-4 mr-1" />
          Upload
        </Button>
        <Button
          type="button"
          variant={mode === 'url' ? 'default' : 'outline'}
          size="sm"
          onClick={() => setMode('url')}
          className={mode === 'url' ? 'bg-primary' : ''}
        >
          <Link className="w-4 h-4 mr-1" />
          URL
        </Button>
      </div>

      {/* Upload Mode */}
      {mode === 'upload' && (
        <div
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          className={`
            relative border-2 border-dashed rounded-xl p-8 text-center transition-all
            ${isDragging 
              ? 'border-primary bg-primary/10' 
              : 'border-white/20 hover:border-white/40'
            }
            ${isUploading ? 'opacity-50 pointer-events-none' : ''}
          `}
        >
          <input
            type="file"
            multiple
            accept="image/jpeg,image/png,image/gif,image/webp"
            onChange={handleFileSelect}
            className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            disabled={isUploading}
            data-testid="file-input"
          />
          
          <div className="flex flex-col items-center gap-3">
            {isUploading ? (
              <Loader2 className="w-10 h-10 text-primary animate-spin" />
            ) : (
              <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center">
                <Upload className="w-6 h-6 text-muted-foreground" />
              </div>
            )}
            
            <div>
              <p className="font-medium">
                {isUploading ? 'Uploading...' : 'Drag & drop images here'}
              </p>
              <p className="text-sm text-muted-foreground mt-1">
                or click to browse (max 5MB each)
              </p>
            </div>
          </div>
        </div>
      )}

      {/* URL Mode */}
      {mode === 'url' && (
        <div className="flex gap-2">
          <Input
            placeholder="Paste image URL..."
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && (e.preventDefault(), addUrlImage())}
            data-testid="image-url-input"
          />
          <Button type="button" onClick={addUrlImage} variant="outline">
            Add
          </Button>
        </div>
      )}

      {/* Image Preview Grid */}
      {images.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
          {images.map((img, index) => (
            <div
              key={index}
              className="relative aspect-square rounded-lg overflow-hidden bg-white/5 border border-white/10 group"
            >
              <img
                src={img}
                alt={`Preview ${index + 1}`}
                className="w-full h-full object-cover"
                onError={(e) => {
                  e.target.src = 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><rect fill="%23333" width="100" height="100"/><text x="50%" y="50%" fill="%23666" text-anchor="middle" dy=".3em">Error</text></svg>';
                }}
              />
              
              <button
                type="button"
                onClick={() => removeImage(index)}
                className="absolute top-2 right-2 w-7 h-7 rounded-full bg-black/70 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-red-500"
                data-testid={`remove-image-${index}`}
              >
                <X className="w-4 h-4" />
              </button>
              
              {index === 0 && (
                <span className="absolute bottom-2 left-2 text-xs px-2 py-1 rounded bg-primary/90 font-medium">
                  Main
                </span>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Helper Text */}
      <p className="text-xs text-muted-foreground">
        {images.length}/{maxImages} images • JPG, PNG, GIF, WebP • Max 5MB each
      </p>
    </div>
  );
};

export default ImageUploader;
