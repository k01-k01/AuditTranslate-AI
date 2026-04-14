package com.example.demo_test.service;

import com.example.demo_test.entity.AuditTerm;
import com.example.demo_test.mapper.AuditTermMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.*;
import org.springframework.beans.factory.annotation.Value;
import java.util.*;

@Service
@RequiredArgsConstructor
@Slf4j
public class AuditTermService {
    
    private final AuditTermMapper auditTermMapper;
    private final RestTemplate restTemplate;
    
    @Value("${embedding.base-url}")
    private String embeddingUrl;
    
    // 获取所有术语
    public List<AuditTerm> getAllTerms() {
        return auditTermMapper.findAll();
    }
    
    // 根据ID获取术语
    public AuditTerm getTermById(Long id) {
        return auditTermMapper.findById(id);
    }
    
    // 创建术语
    public AuditTerm createTerm(AuditTerm term) {
        auditTermMapper.insert(term);
        
        // 同步到向量数据库
        try {
            syncTermToVectorDb(term);
        } catch (Exception e) {
            log.error("同步术语到向量库失败", e);
        }
        
        return term;
    }
    
    // 批量创建术语
    public List<AuditTerm> createTerms(List<AuditTerm> terms) {
        for (AuditTerm term : terms) {
            auditTermMapper.insert(term);
        }
        
        // 批量同步到向量数据库
        try {
            syncTermsToVectorDb(terms);
        } catch (Exception e) {
            log.error("批量同步术语到向量库失败", e);
        }
        
        return terms;
    }
    
    // 更新术语
    public AuditTerm updateTerm(Long id, AuditTerm termDetails) {
        AuditTerm term = auditTermMapper.findById(id);
        if (term == null) {
            throw new RuntimeException("术语不存在");
        }
        
        term.setChinese(termDetails.getChinese());
        term.setEnglish(termDetails.getEnglish());
        term.setCategory(termDetails.getCategory());
        term.setDescription(termDetails.getDescription());
        
        auditTermMapper.update(term);
        return term;
    }
    
    // 删除术语
    public void deleteTerm(Long id) {
        AuditTerm term = auditTermMapper.findById(id);
        if (term == null) {
            throw new RuntimeException("术语不存在");
        }
        
        // 从向量数据库删除
        try {
            deleteTermFromVectorDb(term.getVectorId());
        } catch (Exception e) {
            log.error("从向量库删除术语失败", e);
        }
        
        auditTermMapper.deleteById(id);
    }
    
    // 搜索相关术语
    public List<AuditTerm> searchRelatedTerms(String query) {
        try {
            // 调用Embedding服务进行向量检索
            Map<String, Object> searchRequest = new HashMap<>();
            searchRequest.put("query", query);
            searchRequest.put("collection_name", "audit_terms");
            searchRequest.put("top_k", 10);
            
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<Map<String, Object>> request = new HttpEntity<>(searchRequest, headers);
            
            ResponseEntity<Map> response = restTemplate.postForEntity(
                embeddingUrl + "/search",
                request,
                Map.class
            );
            
            if (response.getStatusCode() == HttpStatus.OK && response.getBody() != null) {
                List<Map<String, Object>> metadatas = (List<Map<String, Object>>) response.getBody().get("metadatas");
                List<AuditTerm> results = new ArrayList<>();
                
                if (metadatas != null) {
                    for (Map<String, Object> metadata : metadatas) {
                        AuditTerm term = new AuditTerm();
                        term.setChinese((String) metadata.get("chinese"));
                        term.setEnglish((String) metadata.get("english"));
                        term.setCategory((String) metadata.get("category"));
                        results.add(term);
                    }
                }
                return results;
            }
        } catch (Exception e) {
            log.error("搜索术语失败", e);
        }
        
        return new ArrayList<>();
    }
    
    // 同步单个术语到向量库
    private void syncTermToVectorDb(AuditTerm term) {
        Map<String, Object> termItem = new HashMap<>();
        termItem.put("id", "term_" + term.getId());
        termItem.put("chinese", term.getChinese());
        termItem.put("english", term.getEnglish());
        termItem.put("category", term.getCategory() != null ? term.getCategory() : "");
        termItem.put("description", term.getDescription() != null ? term.getDescription() : "");
        
        Map<String, Object> request = new HashMap<>();
        request.put("terms", Collections.singletonList(termItem));
        request.put("collection_name", "audit_terms");
        
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        HttpEntity<Map<String, Object>> httpRequest = new HttpEntity<>(request, headers);
        
        restTemplate.postForEntity(embeddingUrl + "/terms/add", httpRequest, String.class);
        
        term.setVectorId("term_" + term.getId());
        auditTermMapper.update(term);
    }
    
    // 批量同步术语到向量库
    private void syncTermsToVectorDb(List<AuditTerm> terms) {
        List<Map<String, Object>> termItems = new ArrayList<>();
        
        for (AuditTerm term : terms) {
            Map<String, Object> termItem = new HashMap<>();
            termItem.put("id", "term_" + term.getId());
            termItem.put("chinese", term.getChinese());
            termItem.put("english", term.getEnglish());
            termItem.put("category", term.getCategory() != null ? term.getCategory() : "");
            termItem.put("description", term.getDescription() != null ? term.getDescription() : "");
            termItems.add(termItem);
        }
        
        Map<String, Object> request = new HashMap<>();
        request.put("terms", termItems);
        request.put("collection_name", "audit_terms");
        
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        HttpEntity<Map<String, Object>> httpRequest = new HttpEntity<>(request, headers);
        
        restTemplate.postForEntity(embeddingUrl + "/terms/add", httpRequest, String.class);
        
        for (AuditTerm term : terms) {
            term.setVectorId("term_" + term.getId());
        }
        auditTermMapper.update(terms.get(0));
    }
    
    // 从向量库删除术语
    private void deleteTermFromVectorDb(String vectorId) {
        if (vectorId != null) {
            restTemplate.delete(embeddingUrl + "/terms/audit_terms/" + vectorId);
        }
    }
}
