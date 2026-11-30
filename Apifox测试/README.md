##Apifox接口测试记录
[Uploading 接口测试工具.apifox.json…]()
{
  "apifoxProject": "1.0.0",
  "$schema": {
    "app": "apifox",
    "type": "project",
    "version": "1.2.0"
  },
  "info": {
    "name": "新建项目",
    "description": "",
    "mockRule": {
      "rules": [],
      "enableSystemRule": true
    }
  },
  "projectSetting": {
    "id": "9153759",
    "auth": {},
    "securityScheme": {},
    "gateway": [],
    "language": "zh-CN",
    "apiStatuses": [
      "developing",
      "testing",
      "released",
      "deprecated"
    ],
    "mockSettings": {},
    "preProcessors": [],
    "postProcessors": [],
    "advancedSettings": {
      "allowAutomationWriteAutomationCreatedSprintBranch": true,
      "enableJsonc": false,
      "enableBigint": false,
      "responseValidate": true,
      "enableTestScenarioSetting": false,
      "enableYAPICompatScript": false,
      "isDefaultUrlEncoding": 2,
      "publishedDocUrlRules": {
        "defaultRule": "RESOURCE_KEY_ONLY",
        "resourceKeyStandard": "NEW",
        "enableHierarchicalSlug": false
      }
    },
    "initialDisabledMockIds": [],
    "servers": [
      {
        "id": "default",
        "name": "默认服务",
        "moduleId": 8982725
      }
    ],
    "cloudMock": {
      "enable": false,
      "security": "free",
      "tokenKey": "apifoxToken",
      "isCreatedAutomaticallyByDefaultConfigFromAdmin": true
    }
  },
  "apiCollection": [
    {
      "name": "根目录",
      "id": 100874167,
      "auth": {},
      "securityScheme": {},
      "parentId": 0,
      "serverId": "",
      "description": "",
      "identityPattern": {
        "httpApi": {
          "type": "methodAndPath",
          "bodyType": "",
          "fields": []
        }
      },
      "shareSettings": {},
      "visibility": "SHARED",
      "moduleId": 8982725,
      "preProcessors": [
        {
          "id": "inheritProcessors",
          "type": "inheritProcessors",
          "data": {}
        }
      ],
      "postProcessors": [
        {
          "id": "inheritProcessors",
          "type": "inheritProcessors",
          "data": {}
        }
      ],
      "inheritPostProcessors": {},
      "inheritPreProcessors": {},
      "items": [
        {
          "name": "api-test-project.json",
          "api": {
            "id": "542961601",
            "method": "get",
            "path": "http://t.weather.itboy.net/api/weather/city/101010100",
            "parameters": {},
            "auth": {},
            "securityScheme": {},
            "commonParameters": {
              "query": [],
              "body": [],
              "cookie": [],
              "header": []
            },
            "responses": [
              {
                "id": "109741341",
                "code": 200,
                "name": "成功",
                "jsonSchema": {
                  "type": "object",
                  "properties": {
                    "message": {
                      "type": "string"
                    },
                    "status": {
                      "type": "integer"
                    },
                    "date": {
                      "type": "string"
                    },
                    "time": {
                      "type": "string"
                    },
                    "cityInfo": {
                      "type": "object",
                      "properties": {
                        "city": {
                          "type": "string"
                        },
                        "citykey": {
                          "type": "string"
                        },
                        "parent": {
                          "type": "string"
                        },
                        "updateTime": {
                          "type": "string"
                        }
                      },
                      "required": [
                        "city",
                        "citykey",
                        "parent",
                        "updateTime"
                      ]
                    },
                    "data": {
                      "type": "object",
                      "properties": {
                        "shidu": {
                          "type": "string"
                        },
                        "pm25": {
                          "type": "integer"
                        },
                        "pm10": {
                          "type": "integer"
                        },
                        "quality": {
                          "type": "string"
                        },
                        "wendu": {
                          "type": "string"
                        },
                        "ganmao": {
                          "type": "string"
                        },
                        "forecast": {
                          "type": "array",
                          "items": {
                            "type": "object",
                            "properties": {
                              "date": {
                                "type": "string"
                              },
                              "high": {
                                "type": "string"
                              },
                              "low": {
                                "type": "string"
                              },
                              "ymd": {
                                "type": "string"
                              },
                              "week": {
                                "type": "string"
                              },
                              "sunrise": {
                                "type": "string"
                              },
                              "sunset": {
                                "type": "string"
                              },
                              "aqi": {
                                "type": "integer"
                              },
                              "fx": {
                                "type": "string"
                              },
                              "fl": {
                                "type": "string"
                              },
                              "type": {
                                "type": "string"
                              },
                              "notice": {
                                "type": "string"
                              }
                            },
                            "required": [
                              "date",
                              "high",
                              "low",
                              "ymd",
                              "week",
                              "sunrise",
                              "sunset",
                              "aqi",
                              "fx",
                              "fl",
                              "type",
                              "notice"
                            ]
                          }
                        },
                        "yesterday": {
                          "type": "object",
                          "properties": {
                            "date": {
                              "type": "string"
                            },
                            "high": {
                              "type": "string"
                            },
                            "low": {
                              "type": "string"
                            },
                            "ymd": {
                              "type": "string"
                            },
                            "week": {
                              "type": "string"
                            },
                            "sunrise": {
                              "type": "string"
                            },
                            "sunset": {
                              "type": "string"
                            },
                            "aqi": {
                              "type": "integer"
                            },
                            "fx": {
                              "type": "string"
                            },
                            "fl": {
                              "type": "string"
                            },
                            "type": {
                              "type": "string"
                            },
                            "notice": {
                              "type": "string"
                            }
                          },
                          "required": [
                            "date",
                            "high",
                            "low",
                            "ymd",
                            "week",
                            "sunrise",
                            "sunset",
                            "aqi",
                            "fx",
                            "fl",
                            "type",
                            "notice"
                          ]
                        }
                      },
                      "required": [
                        "shidu",
                        "pm25",
                        "pm10",
                        "quality",
                        "wendu",
                        "ganmao",
                        "forecast",
                        "yesterday"
                      ]
                    }
                  },
                  "required": [
                    "message",
                    "status",
                    "date",
                    "time",
                    "cityInfo",
                    "data"
                  ]
                },
                "contentType": "json"
              }
            ],
            "responseExamples": [],
            "requestBody": {
              "type": "none",
              "parameters": [],
              "required": true,
              "mediaType": "",
              "examples": [],
              "oasExtensions": ""
            },
            "description": "",
            "tags": [],
            "status": "developing",
            "serverId": "",
            "operationId": "",
            "sourceUrl": "",
            "ordering": 10,
            "cases": [],
            "mocks": [],
            "customApiFields": "{}",
            "advancedSettings": {
              "disabledSystemHeaders": {}
            },
            "mockScript": {},
            "codeSamples": [],
            "commonResponseStatus": {},
            "responseChildren": [],
            "visibility": "INHERITED",
            "moduleId": 8982725,
            "oasExtensions": "",
            "type": "http",
            "preProcessors": [],
            "postProcessors": [
              {
                "type": "assertion",
                "data": {
                  "name": "",
                  "subject": "responseJson",
                  "comparison": "equal",
                  "value": "北京市",
                  "path": "$.cityInfo.city",
                  "multipleValue": [],
                  "extractSettings": {
                    "expression": "$.cityInfo.city",
                    "continueExtractorSettings": {
                      "isContinueExtractValue": false,
                      "JsonArrayValueIndexValue": ""
                    }
                  }
                },
                "defaultEnable": false,
                "enable": true,
                "id": "xJsCSq8dF0dpiDUraTZwe"
              }
            ],
            "inheritPostProcessors": {},
            "inheritPreProcessors": {}
          }
        }
      ]
    }
  ],
  "socketCollection": [],
  "docCollection": [],
  "webSocketCollection": [],
  "socketIOCollection": [],
  "mcpClientCollection": [],
  "responseCollection": [],
  "schemaCollection": [],
  "securitySchemeCollection": [],
  "oasComponentCollection": [],
  "requestCollection": [
    {
      "name": "根目录",
      "children": [],
      "ordering": [
        "requestFolder.10601261"
      ],
      "items": []
    }
  ],
  "environments": [],
  "commonScripts": [],
  "globalVariables": [],
  "commonParameters": null,
  "customFunctions": [],
  "projectTestCaseCategories": [
    {
      "id": 14981396,
      "name": "正向",
      "description": "有效的输入和正确的预期结果,代表典型的用法。"
    },
    {
      "id": 14981397,
      "name": "负向",
      "description": "消极的、无效的输入,如缺少字段、错误的类型、不支持的方法等。"
    },
    {
      "id": 14981398,
      "name": "边界值",
      "description": "极端或边缘条件,如最大字符串长度、空值、零、null等"
    },
    {
      "id": 14981399,
      "name": "安全性",
      "description": "可能暴露API安全性风险的测试用例。"
    },
    {
      "id": 14981400,
      "name": "其他",
      "description": "其他未归属的测试用例。"
    }
  ],
  "projectTestCaseTags": [
    {
      "id": 76402611,
      "name": "仅传必要字段",
      "description": "仅发送具有有效值的必填字段,省略所有可选字段,以测试最小有效请求。"
    },
    {
      "id": 76402612,
      "name": "语义合法",
      "description": "使用语法正确且在业务逻辑或域上下文中也有意义的值。"
    },
    {
      "id": 76402613,
      "name": "覆盖枚举组合",
      "description": "对所有枚举型参数,应用正交设计系统地构建参数及其枚举值的测试用例组合,专用于测试枚举覆盖率"
    },
    {
      "id": 76402614,
      "name": "其他正向",
      "description": "提供符合API规范的真实有效的输入,产生正确和预期的结果。"
    },
    {
      "id": 76402615,
      "name": "缺失必填字段",
      "description": "在请求主体或参数中省略一个或多个必需字段。"
    },
    {
      "id": 76402616,
      "name": "无效值",
      "description": "提供的值类型和格式正确,但在逻辑上对该字段无效。"
    },
    {
      "id": 76402617,
      "name": "类型错误",
      "description": "使用数据类型不正确的值,例如发送字符串而不是整数。"
    },
    {
      "id": 76402618,
      "name": "格式错误",
      "description": "以不正确的格式提供值,例如,错误的日期模式,格式错误的电子邮件地址。"
    },
    {
      "id": 76402619,
      "name": "语义非法",
      "description": "使用语法正确且格式正确的值,这些值在逻辑上不可能或违反域规则。"
    },
    {
      "id": 76402620,
      "name": "其他负向",
      "description": "提供无效或意外的输入,应触发错误处理或拒绝API。"
    },
    {
      "id": 76402621,
      "name": "Null",
      "description": "必须是 JSON 字面量 `null`(不是空的,也不是 \"null\")。"
    },
    {
      "id": 76402622,
      "name": "零值",
      "description": "必须是数字字面值0。"
    },
    {
      "id": 76402623,
      "name": "空值",
      "description": "必须是\"\"。"
    },
    {
      "id": 76402624,
      "name": "极大值",
      "description": "Max/min值 - 为数字或日期字段提供精确的最小值和最大值。"
    },
    {
      "id": 76402625,
      "name": "极小值",
      "description": "Max/min值 - 为数字或日期字段提供精确的最小值和最大值。"
    },
    {
      "id": 76402626,
      "name": "超出最大边界值",
      "description": "过长/过短字符串 - 提供超出允许的最小或最大边界的值。"
    },
    {
      "id": 76402627,
      "name": "超出最小边界值",
      "description": "过长/过短字符串 - 提供超出允许的最小或最大边界的值。"
    },
    {
      "id": 76402628,
      "name": "字符串过长",
      "description": "超出范围的值 - 提供大于允许的最大长度或小于要求的最小长度的字符串。"
    },
    {
      "id": 76402629,
      "name": "字符串过短",
      "description": "超出范围的值 - 提供大于允许的最大长度或小于要求的最小长度的字符串。"
    },
    {
      "id": 76402630,
      "name": "对象级别授权缺失",
      "description": "对象级别授权缺失 - 用户在没有适当授权的情况下访问或操作数据对象。"
    },
    {
      "id": 76402631,
      "name": "访问控制",
      "description": "基于角色、权限或属性来限制用户能访问哪些资源、能执行哪些操作"
    },
    {
      "id": 76402632,
      "name": "认证失败",
      "description": "认证失败 - 认证薄弱、配置错误或被绕过,导致未授权访问。"
    },
    {
      "id": 76402633,
      "name": "SQL注入",
      "description": "在输入字段中插入恶意SQL代码,测试是否存在SQL注入漏洞。"
    },
    {
      "id": 76402634,
      "name": "XSS注入",
      "description": "注入JavaScript或HTML标签来测试跨站点脚本漏洞。"
    },
    {
      "id": 76402635,
      "name": "模糊输入",
      "description": "发送大型或随机生成的有效载荷,以测试输入的有效性和稳定性。"
    },
    {
      "id": 76402636,
      "name": "命令行注入",
      "description": "将shell命令插入输入以测试命令执行漏洞。"
    },
    {
      "id": 76402637,
      "name": "JSON注入",
      "description": "插入恶意或意外的JSON结构来测试解析和验证。"
    },
    {
      "id": 76402638,
      "name": "NoSQL注入",
      "description": "提供NoSQL特定的恶意查询或操作符来测试注入漏洞。"
    },
    {
      "id": 76402639,
      "name": "其他",
      "description": "其他未归属的测试用例。"
    }
  ],
  "projectAssociations": [],
  "moduleSettings": [
    {
      "id": "8982725",
      "name": "默认模块",
      "description": "",
      "moduleVariables": [],
      "openApiInfo": {}
    }
  ]
}
