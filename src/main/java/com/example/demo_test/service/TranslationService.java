package com.example.demo_test.service;

import com.example.demo_test.entity.AuditTerm;
import com.example.demo_test.entity.TranslationHistory;
import com.example.demo_test.mapper.TranslationHistoryMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;
import java.util.*;

@Service
@RequiredArgsConstructor
@Slf4j
public class TranslationService {
    
    private final AuditTermService auditTermService;
    private final TranslationHistoryMapper translationHistoryMapper;
    private final RestTemplate restTemplate;
    
    @Value("${embedding.base-url}")
    private String embeddingUrl;
    
    @Value("${deepseek.api-key}")
    private String deepseekApiKey;
    
    @Value("${deepseek.base-url}")
    private String deepseekBaseUrl;
    
    @Value("${deepseek.model}")
    private String deepseekModel;
    
    /**
     * 翻译方法
     * 
     * 将翻译请求转发到Python的RAG翻译服务（完整流程：意图识别、实体抽取、三路检索、RRF融合、AI生成）
     */
    public Map<String, Object> translate(String text, String direction) {
        Map<String, Object> result = new HashMap<>();
        
        try {
            // 构建转发到Python服务的请求
            Map<String, Object> pythonRequest = new HashMap<>();
            pythonRequest.put("text", text);
            
            // 设置语言方向
            if ("zh2en".equals(direction)) {
                pythonRequest.put("source_lang", "中文");
                pythonRequest.put("target_lang", "英文");
            } else {
                pythonRequest.put("source_lang", "英文");
                pythonRequest.put("target_lang", "中文");
            }
            
            // 调用Python的RAG翻译接口
            String url = embeddingUrl + "/api/v1/translate";
            
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<Map<String, Object>> httpRequest = new HttpEntity<>(pythonRequest, headers);
            
            ResponseEntity<Map> response = restTemplate.postForEntity(url, httpRequest, Map.class);
            
            if (response.getStatusCode() == HttpStatus.OK && response.getBody() != null) {
                Map<String, Object> pythonResponse = response.getBody();
                
                if (Boolean.TRUE.equals(pythonResponse.get("success"))) {
                    // 保存翻译历史
                    TranslationHistory history = new TranslationHistory();
                    history.setSourceText(text);
                    history.setTranslatedText((String) pythonResponse.get("translated_text"));
                    history.setTranslationType(direction);
                    history.setSourceLanguage((String) pythonResponse.get("source_lang"));
                    history.setTargetLanguage((String) pythonResponse.get("target_lang"));
                    translationHistoryMapper.insert(history);
                    
                    // 返回结果
                    result.put("success", true);
                    result.put("original", text);
                    result.put("translated", pythonResponse.get("translated_text"));
                    result.put("source_lang", pythonResponse.get("source_lang"));
                    result.put("target_lang", pythonResponse.get("target_lang"));
                    result.put("documents", pythonResponse.get("documents"));
                } else {
                    result.put("success", false);
                    result.put("error", pythonResponse.getOrDefault("detail", "翻译服务返回失败"));
                }
            } else {
                throw new Exception("Python翻译服务响应异常");
            }
            
        } catch (Exception e) {
            log.error("翻译失败", e);
            result.put("success", false);
            result.put("error", e.getMessage());
        }
        
        return result;
    }
    
    public List<TranslationHistory> getHistory(int limit) {
        return translationHistoryMapper.findAll();
    }
    
    public void deleteHistory(Long id) {
        translationHistoryMapper.deleteById(id);
    }
    
    public void clearHistory() {
        List<TranslationHistory> all = translationHistoryMapper.findAll();
        for (TranslationHistory history : all) {
            translationHistoryMapper.deleteById(history.getId());
        }
    }
}
