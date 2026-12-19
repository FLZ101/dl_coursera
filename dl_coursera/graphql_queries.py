GRAPHQL_START_ATTEMPT = r'''
mutation Submission_StartAttempt($courseId: ID!, $itemId: ID!) {
  Submission_StartAttempt(input: {courseId: $courseId, itemId: $itemId}) {
    ... on Submission_StartAttemptSuccess {
      submissionState {
        assignment {
          id
          __typename
        }
        __typename
      }
      __typename
    }
    ... on Submission_StartAttemptFailure {
      errors {
        errorCode
        __typename
      }
      __typename
    }
    __typename
  }
}
'''

GRAPHQL_QUERY_QUIZ_STATE = r'''
fragment CmlFields on CmlContent {
  cmlValue
  __typename
}

fragment HtmlFields on Submission_HtmlContent {
  value
  __typename
}

fragment ChoiceQuestion on Submission_MultipleChoiceQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    options {
      optionId: id
      display {
        ...CmlFields
        ...HtmlFields
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment CheckboxQuestion on Submission_CheckboxQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    options {
      optionId: id
      display {
        ...CmlFields
        ...HtmlFields
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment CheckboxReflectQuestion on Submission_CheckboxReflectQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    options {
      optionId: id
      display {
        ...CmlFields
        ...HtmlFields
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment ReflectChoiceQuestion on Submission_MultipleChoiceReflectQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    options {
      optionId: id
      display {
        ...CmlFields
        ...HtmlFields
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment TextQuestion on Submission_PlainTextQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment RegexQuestion on Submission_RegexQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment ExactTextQuestion on Submission_TextExactMatchQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment ReflectTextQuestion on Submission_TextReflectQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment RichTextQuestion on Submission_RichTextQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment NumericQuestion on Submission_NumericQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment UrlQuestion on Submission_UrlQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment MathQuestion on Submission_MathQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment CodeQuestion on Submission_CodeExpressionQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment FileQuestion on Submission_FileUploadQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment WidgetQuestion on Submission_WidgetQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment FillableBlanksQuestion on Submission_MultipleFillableBlanksQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment OffPlatformQuestion on Submission_OffPlatformQuestion {
  partId: id
  questionSchema {
    prompt {
      ...CmlFields
      ...HtmlFields
      __typename
    }
    __typename
  }
  __typename
}

fragment TextBlockPart on Submission_TextBlock {
  partId: id
  title
  body {
    ...CmlFields
    __typename
  }
  __typename
}

query QueryState($courseId: ID!, $itemId: ID!) {
  SubmissionState {
    queryState(courseId: $courseId, itemId: $itemId) {
      __typename
      ... on Submission_QueryStateFailure {
        errors {
          errorCode
          __typename
        }
        __typename
      }
      ... on Submission_SubmissionState {
        allowedAction
        attempts {
          inProgressAttempt {
            draft {
              id
              instructions {
                overview {
                  ...CmlFields
                  ...HtmlFields
                  __typename
                }
                __typename
              }
              parts {
                ...ChoiceQuestion
                ...CheckboxQuestion
                ...CheckboxReflectQuestion
                ...ReflectChoiceQuestion
                ...TextQuestion
                ...RegexQuestion
                ...ExactTextQuestion
                ...ReflectTextQuestion
                ...RichTextQuestion
                ...NumericQuestion
                ...UrlQuestion
                ...MathQuestion
                ...CodeQuestion
                ...FileQuestion
                ...WidgetQuestion
                ...FillableBlanksQuestion
                ...OffPlatformQuestion
                ...TextBlockPart
              }
              __typename
            }
            __typename
          }
          lastSubmission {
            submission {
              id
              instructions {
                overview {
                  ...CmlFields
                  ...HtmlFields
                  __typename
                }
                __typename
              }
              parts {
                ...ChoiceQuestion
                ...CheckboxQuestion
                ...CheckboxReflectQuestion
                ...ReflectChoiceQuestion
                ...TextQuestion
                ...RegexQuestion
                ...ExactTextQuestion
                ...ReflectTextQuestion
                ...RichTextQuestion
                ...NumericQuestion
                ...UrlQuestion
                ...MathQuestion
                ...CodeQuestion
                ...FileQuestion
                ...WidgetQuestion
                ...FillableBlanksQuestion
                ...OffPlatformQuestion
                ...TextBlockPart
              }
              __typename
            }
            __typename
          }
          __typename
        }
        __typename
      }
      __typename
    }
    __typename
  }
}
'''
