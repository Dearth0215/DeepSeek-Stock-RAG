# demo 项目说明书

## 项目概述

- **项目名称**: demo
- **类型**: Spring Boot 应用 (Java)
- **GroupId**: com.example
- **ArtifactId**: demo
- **版本**: 0.0.1-SNAPSHOT

## 技术栈

| 技术 | 版本 |
|------|------|
| Java | 17 (运行于 25.0.2) |
| Spring Boot | 4.1.0 |
| Maven | 3.9.16 |
| JUnit | 5 (Spring Boot Starter Test) |

## 项目结构

```
D:\demo
├── pom.xml                          # Maven 构建配置
├── mvnw / mvnw.cmd                  # Maven Wrapper
├── .gitignore / .gitattributes      # Git 配置
├── .idea/                           # IDE 配置
├── src/
│   ├── main/
│   │   ├── java/com/example/demo/
│   │   │   └── DemoApplication.java # 应用入口
│   │   └── resources/
│   │       └── application.properties # 应用配置
│   └── test/
│       └── java/com/example/demo/
│           └── DemoApplicationTests.java # 测试入口
├── target/                          # 编译输出目录
└── PROJECT_README.md                # 本文件
```

## 核心代码说明

### 入口类 `DemoApplication.java`
- 使用 `@SpringBootApplication` 注解
- `main` 方法调用 `SpringApplication.run()` 启动应用
- 当前为最小骨架项目，无自定义业务代码

### 测试类 `DemoApplicationTests.java`
- `@SpringBootTest` 加载完整 Spring 上下文
- `contextLoads()` 验证应用上下文能否正常启动

### 配置文件 `application.properties`
- 仅配置了 `spring.application.name=demo`

## 依赖清单（pom.xml）

- `spring-boot-starter` — Spring Boot 核心启动器
- `spring-boot-starter-test` — 测试依赖（JUnit 5、Mockito 等）
- `spring-boot-maven-plugin` — 打包插件

## 构建 & 运行命令

```bash
# 编译
./mvnw compile

# 运行测试
./mvnw test

# 打包
./mvnw package

# 运行应用
java -jar target/demo-0.0.1-SNAPSHOT.jar
```

## 开发建议

1. 当前项目为空白骨架，可按需添加 Controller、Service、Repository 等业务层
2. 如需 Web 功能，添加 `spring-boot-starter-web` 依赖
3. 如需数据库，添加 `spring-boot-starter-data-jpa` 及对应数据库驱动
4. 建议在 `application.properties` 中配置服务端口、数据库连接等
