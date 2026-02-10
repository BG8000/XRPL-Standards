import { useState } from "react";
import SwaggerUI from "swagger-ui-react";
import "swagger-ui-react/swagger-ui.css";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";
import { Button } from "./ui/button";
import { FileJson, Maximize2, Minimize2, ExternalLink } from "lucide-react";

// Custom CSS to match dark theme
const swaggerDarkStyles = `
.swagger-ui {
  background: transparent;
  font-family: inherit;
}
.swagger-ui .info {
  margin: 20px 0;
}
.swagger-ui .info .title {
  color: #fff;
  font-family: 'Chivo', sans-serif;
}
.swagger-ui .info .description {
  color: #a1a1aa;
}
.swagger-ui .scheme-container {
  background: rgba(255,255,255,0.05);
  box-shadow: none;
  padding: 15px;
  border-radius: 8px;
}
.swagger-ui .opblock {
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: 8px;
  margin-bottom: 10px;
}
.swagger-ui .opblock .opblock-summary {
  border: none;
}
.swagger-ui .opblock.opblock-get {
  border-color: rgba(97, 175, 254, 0.3);
  background: rgba(97, 175, 254, 0.05);
}
.swagger-ui .opblock.opblock-post {
  border-color: rgba(73, 204, 144, 0.3);
  background: rgba(73, 204, 144, 0.05);
}
.swagger-ui .opblock.opblock-put {
  border-color: rgba(252, 161, 48, 0.3);
  background: rgba(252, 161, 48, 0.05);
}
.swagger-ui .opblock.opblock-delete {
  border-color: rgba(249, 62, 62, 0.3);
  background: rgba(249, 62, 62, 0.05);
}
.swagger-ui .opblock .opblock-summary-method {
  border-radius: 4px;
  font-size: 12px;
  font-weight: bold;
  min-width: 70px;
}
.swagger-ui .opblock .opblock-summary-description {
  color: #e4e4e7;
}
.swagger-ui .opblock .opblock-summary-path {
  color: #fff;
}
.swagger-ui .opblock .opblock-body {
  background: rgba(0,0,0,0.2);
}
.swagger-ui .opblock-description-wrapper p {
  color: #a1a1aa;
}
.swagger-ui .model-box {
  background: rgba(0,0,0,0.2);
  border-radius: 4px;
}
.swagger-ui .model {
  color: #e4e4e7;
}
.swagger-ui .model-title {
  color: #fff;
}
.swagger-ui table.model tbody tr td {
  color: #a1a1aa;
  border-color: rgba(255,255,255,0.1);
}
.swagger-ui .parameter__name {
  color: #fff;
}
.swagger-ui .parameter__type {
  color: #7c3aed;
}
.swagger-ui .response-col_status {
  color: #fff;
}
.swagger-ui .response-col_description {
  color: #a1a1aa;
}
.swagger-ui .btn {
  background: rgba(124, 58, 237, 0.2);
  border: 1px solid rgba(124, 58, 237, 0.3);
  color: #7c3aed;
  border-radius: 20px;
}
.swagger-ui .btn:hover {
  background: rgba(124, 58, 237, 0.3);
}
.swagger-ui .btn.execute {
  background: #7c3aed;
  color: white;
}
.swagger-ui select {
  background: rgba(0,0,0,0.3);
  border: 1px solid rgba(255,255,255,0.2);
  color: #fff;
  border-radius: 4px;
}
.swagger-ui input[type=text], .swagger-ui textarea {
  background: rgba(0,0,0,0.3);
  border: 1px solid rgba(255,255,255,0.2);
  color: #fff;
  border-radius: 4px;
}
.swagger-ui .servers > label {
  color: #a1a1aa;
}
.swagger-ui .servers-title {
  color: #fff;
}
.swagger-ui .markdown p, .swagger-ui .markdown code {
  color: #a1a1aa;
}
.swagger-ui code {
  background: rgba(0,0,0,0.3);
  color: #7c3aed;
}
`;

export function OpenAPIViewer({ spec, specUrl, serviceName }) {
  const [expanded, setExpanded] = useState(false);

  if (!spec && !specUrl) return null;

  return (
    <Card className={`glass border-white/5 ${expanded ? 'fixed inset-4 z-50 overflow-auto' : ''}`}>
      <style>{swaggerDarkStyles}</style>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-base flex items-center gap-2">
          <FileJson className="w-5 h-5 text-green-400" />
          API Documentation
        </CardTitle>
        <div className="flex gap-2">
          {specUrl && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => window.open(specUrl, '_blank')}
              className="rounded-full"
            >
              <ExternalLink className="w-4 h-4" />
            </Button>
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setExpanded(!expanded)}
            className="rounded-full"
          >
            {expanded ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
          </Button>
        </div>
      </CardHeader>
      <CardContent className={expanded ? 'h-[calc(100%-60px)] overflow-auto' : 'max-h-[600px] overflow-auto'}>
        <SwaggerUI
          spec={spec}
          url={!spec ? specUrl : undefined}
          docExpansion="list"
          defaultModelsExpandDepth={-1}
          displayRequestDuration={true}
          filter={true}
          showExtensions={false}
          showCommonExtensions={false}
          tryItOutEnabled={true}
          supportedSubmitMethods={['get', 'post', 'put', 'patch', 'delete']}
        />
      </CardContent>
    </Card>
  );
}
