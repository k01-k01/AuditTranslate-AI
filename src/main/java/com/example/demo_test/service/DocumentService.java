package com.example.demo_test.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.multipart.MultipartFile;

import java.util.*;

@Service
@RequiredArgsConstructor
@Slf4j
public class DocumentService {

    private final RestTemplate restTemplate;

    @Value("${embedding.base-url}")
    private String embeddingUrl;

    /**
     * 上传文档到向量数据库
     * 
     * @param files 要上传的文件列表
     * @return 上传结果
     */
    public Map<String, Object> uploadDocuments(MultipartFile[] files) {
        Map<String, Object> result = new HashMap<>();

        try {
            // 构建multipart请求
            String url = embeddingUrl + "/api/v1/documents/upload";

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.MULTIPART_FORM_DATA);

            MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();

            // 添加文件
            for (MultipartFile file : files) {
                if (file != null && !file.isEmpty()) {
                    String filename = file.getOriginalFilename();
                    if (filename != null && (filename.endsWith(".docx") || filename.endsWith(".txt"))) {
                        ByteArrayResource resource = new ByteArrayResource(file.getBytes()) {
                            @Override
                            public String getFilename() {
                                return filename;
                            }
                        };
                        body.add("files", resource);
                        log.info("准备上传文件: {}", filename);
                    } else {
                        log.warn("跳过不支持的文件: {}", filename);
                    }
                }
            }

            if (body.isEmpty()) {
                result.put("success", false);
                result.put("error", "没有找到支持的文件（仅支持 .docx 和 .txt）");
                return result;
            }

            HttpEntity<MultiValueMap<String, Object>> requestEntity = new HttpEntity<>(body, headers);

            // 发送请求
            ResponseEntity<Map> response = restTemplate.postForEntity(url, requestEntity, Map.class);

            if (response.getStatusCode() == HttpStatus.OK && response.getBody() != null) {
                Map<String, Object> pythonResponse = response.getBody();

                result.put("success", Boolean.TRUE.equals(pythonResponse.get("success")));
                result.put("uploaded", pythonResponse.get("uploaded"));
                result.put("total_chunks", pythonResponse.get("total_chunks"));
                result.put("files", pythonResponse.get("files"));

                if (Boolean.TRUE.equals(pythonResponse.get("success"))) {
                    log.info("文档上传成功: {} 个文件, {} 个块",
                            pythonResponse.get("uploaded"),
                            pythonResponse.get("total_chunks"));
                } else {
                    result.put("error", "Python服务返回失败");
                }
            } else {
                result.put("success", false);
                result.put("error", "Python服务响应异常");
            }

        } catch (Exception e) {
            log.error("文档上传失败", e);
            result.put("success", false);
            result.put("error", e.getMessage());
        }

        return result;
    }

    /**
     * 获取已索引的文档列表
     * 
     * @return 文档列表
     */
    public Map<String, Object> getDocumentList() {
        Map<String, Object> result = new HashMap<>();

        try {
            String url = embeddingUrl + "/api/v1/documents";

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<String> request = new HttpEntity<>(headers);

            ResponseEntity<Map> response = restTemplate.exchange(url, HttpMethod.GET, request, Map.class);

            if (response.getStatusCode() == HttpStatus.OK && response.getBody() != null) {
                Map<String, Object> pythonResponse = response.getBody();

                result.put("success", Boolean.TRUE.equals(pythonResponse.get("success")));
                result.put("total_count", pythonResponse.get("total_count"));
                result.put("documents", pythonResponse.get("documents"));
            } else {
                result.put("success", false);
                result.put("error", "获取文档列表失败");
            }

        } catch (Exception e) {
            log.error("获取文档列表失败", e);
            result.put("success", false);
            result.put("error", e.getMessage());
        }

        return result;
    }

    /**
     * 删除指定来源的文档
     * 
     * @param source 文档来源（文件名）
     * @return 删除结果
     */
    public Map<String, Object> deleteDocument(String source) {
        Map<String, Object> result = new HashMap<>();

        try {
            // URL编码文件名
            String encodedSource = java.net.URLEncoder.encode(source, "UTF-8");
            String url = embeddingUrl + "/api/v1/documents/" + encodedSource;

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<String> request = new HttpEntity<>(headers);

            ResponseEntity<Map> response = restTemplate.exchange(url, HttpMethod.DELETE, request, Map.class);

            if (response.getStatusCode() == HttpStatus.OK && response.getBody() != null) {
                Map<String, Object> pythonResponse = response.getBody();

                result.put("success", Boolean.TRUE.equals(pythonResponse.get("success")));
                result.put("source", pythonResponse.get("source"));
                result.put("deleted", pythonResponse.get("deleted"));
                result.put("message", pythonResponse.get("message"));
            } else {
                result.put("success", false);
                result.put("error", "删除文档失败");
            }

        } catch (Exception e) {
            log.error("删除文档失败", e);
            result.put("success", false);
            result.put("error", e.getMessage());
        }

        return result;
    }
}
