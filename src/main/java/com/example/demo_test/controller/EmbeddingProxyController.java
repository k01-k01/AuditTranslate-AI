package com.example.demo_test.controller;

import com.example.demo_test.entity.ReportHistory;
import com.example.demo_test.entity.TranslationHistory;
import com.example.demo_test.service.ReportService;
import com.example.demo_test.service.TranslationHistoryService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;

import java.util.Map;

/**
 * Embedding服务代理控制器
 * 
 * 将前端请求转发到Python AI服务，实现：
 * Vue → SpringBoot → Python 的调用架构
 * 同时负责保存翻译和报告的历史记录
 */
@RestController
@RequestMapping("/api/v1")
@RequiredArgsConstructor
@Slf4j
@CrossOrigin(origins = "*")
public class EmbeddingProxyController {
    
    private final RestTemplate restTemplate;
    private final TranslationHistoryService translationHistoryService;
    private final ReportService reportService;
    
    @Value("${embedding.base-url}")
    private String embeddingBaseUrl;
    
    /**
     * 健康检查
     */
    @GetMapping("/health")
    public ResponseEntity<?> healthCheck() {
        try {
            String url = embeddingBaseUrl + "/health";
            ResponseEntity<Map> response = restTemplate.getForEntity(url, Map.class);
            return ResponseEntity.ok(response.getBody());
        } catch (Exception e) {
            log.error("健康检查失败", e);
            return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE)
                    .body(Map.of("status", "unhealthy", "error", e.getMessage()));
        }
    }
    
    /**
     * RAG查询接口
     */
    @PostMapping("/query")
    public ResponseEntity<?> ragQuery(@RequestBody Map<String, Object> request) {
        try {
            String url = embeddingBaseUrl + "/api/v1/query";
            
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<Map<String, Object>> httpRequest = new HttpEntity<>(request, headers);
            
            ResponseEntity<Map> response = restTemplate.postForEntity(url, httpRequest, Map.class);
            return ResponseEntity.ok(response.getBody());
        } catch (Exception e) {
            log.error("RAG查询失败", e);
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                    .body(Map.of("success", false, "error", e.getMessage()));
        }
    }
    
    /**
     * 翻译接口
     * 
     * 将翻译请求转发到Python的RAG翻译服务，并保存历史记录
     */
    @PostMapping("/translate")
    public ResponseEntity<?> translate(@RequestBody Map<String, Object> request) {
        try {
            String url = embeddingBaseUrl + "/api/v1/translate";
            
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<Map<String, Object>> httpRequest = new HttpEntity<>(request, headers);
            
            ResponseEntity<Map> response = restTemplate.postForEntity(url, httpRequest, Map.class);
            
            if (response.getStatusCode() == HttpStatus.OK && response.getBody() != null) {
                Map<String, Object> pythonResponse = response.getBody();
                
                // 保存翻译历史记录
                if (Boolean.TRUE.equals(pythonResponse.get("success"))) {
                    TranslationHistory history = new TranslationHistory();
                    history.setSourceText((String) request.get("text"));
                    history.setTranslatedText((String) pythonResponse.get("translated_text"));
                    history.setSourceLanguage((String) pythonResponse.get("source_lang"));
                    history.setTargetLanguage((String) pythonResponse.get("target_lang"));
                    history.setTranslationType(
                        "中文".equals(history.getSourceLanguage()) ? "zh2en" : "en2zh"
                    );
                    translationHistoryService.save(history);
                    
                    log.info("翻译历史已保存: {}", history.getId());
                }
                
                return ResponseEntity.ok(pythonResponse);
            }
            
            return ResponseEntity.status(HttpStatus.BAD_GATEWAY)
                    .body(Map.of("success", false, "error", "Python服务响应异常"));
                    
        } catch (Exception e) {
            log.error("翻译请求失败", e);
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                    .body(Map.of("success", false, "error", e.getMessage()));
        }
    }
    
    /**
     * 纯检索接口
     */
    @PostMapping("/search")
    public ResponseEntity<?> search(@RequestBody Map<String, Object> request) {
        try {
            String url = embeddingBaseUrl + "/api/v1/search";
            
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<Map<String, Object>> httpRequest = new HttpEntity<>(request, headers);
            
            ResponseEntity<Map> response = restTemplate.postForEntity(url, httpRequest, Map.class);
            return ResponseEntity.ok(response.getBody());
        } catch (Exception e) {
            log.error("检索失败", e);
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                    .body(Map.of("success", false, "error", e.getMessage()));
        }
    }
    
    /**
     * Agent报告生成接口
     * 
     * 将报告生成请求转发到Python，并保存历史记录
     */
    @PostMapping("/agent/report")
    public ResponseEntity<?> generateReport(@RequestBody Map<String, Object> request) {
        try {
            String url = embeddingBaseUrl + "/api/v1/agent/report";
            
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<Map<String, Object>> httpRequest = new HttpEntity<>(request, headers);
            
            ResponseEntity<Map> response = restTemplate.postForEntity(url, httpRequest, Map.class);
            
            if (response.getStatusCode() == HttpStatus.OK && response.getBody() != null) {
                Map<String, Object> pythonResponse = response.getBody();
                
                // 保存报告历史记录
                if (Boolean.TRUE.equals(pythonResponse.get("success"))) {
                    ReportHistory history = new ReportHistory();
                    history.setQuery((String) request.get("query"));
                    history.setReportContent((String) pythonResponse.get("output"));
                    Object processingTime = pythonResponse.get("processing_time");
                    if (processingTime instanceof Number) {
                        history.setProcessingTime(((Number) processingTime).doubleValue());
                    }
                    reportService.save(history);
                    
                    // 在返回结果中添加记录ID，方便前端下载
                    pythonResponse.put("historyId", history.getId());
                    
                    log.info("报告历史已保存: {}", history.getId());
                }
                
                return ResponseEntity.ok(pythonResponse);
            }
            
            return ResponseEntity.status(HttpStatus.BAD_GATEWAY)
                    .body(Map.of("success", false, "error", "Python服务响应异常"));
                    
        } catch (Exception e) {
            log.error("Agent报告生成失败", e);
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                    .body(Map.of("success", false, "error", e.getMessage()));
        }
    }
    
    /**
     * Agent工具列表
     */
    @GetMapping("/agent/tools")
    public ResponseEntity<?> getAgentTools() {
        try {
            String url = embeddingBaseUrl + "/api/v1/agent/tools";
            ResponseEntity<Map> response = restTemplate.getForEntity(url, Map.class);
            return ResponseEntity.ok(response.getBody());
        } catch (Exception e) {
            log.error("获取工具列表失败", e);
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                    .body(Map.of("success", false, "error", e.getMessage()));
        }
    }
    
    /**
     * 获取服务状态
     */
    @GetMapping("/status")
    public ResponseEntity<?> getStatus() {
        try {
            String url = embeddingBaseUrl + "/api/v1/status";
            ResponseEntity<Map> response = restTemplate.getForEntity(url, Map.class);
            return ResponseEntity.ok(response.getBody());
        } catch (Exception e) {
            log.error("获取状态失败", e);
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                    .body(Map.of("status", "error", "error", e.getMessage()));
        }
    }
}
