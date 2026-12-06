const englishTranslations: Record<string, string> = {
  '北京个人住房贷款认定标准通知':
    'Beijing Notice on Individual Housing Loan Classification Standards',

  '北京住房公积金贷款政策解读':
    'Explanation of Beijing Housing Provident Fund Loan Policy',

  '该政策针对的是银行业金融机构的商业性个人住房贷款':
    'This policy applies to commercial individual housing loans issued by banking financial institutions.',

  '家庭成员在本市名下无成套住房的，不论是否已利用贷款购买过住房，银行业金融机构均按首套住房执行住房信贷政策':
    'If household members own no residential property in Beijing, banking financial institutions apply first-home housing credit policies, regardless of whether the household has previously purchased housing using loans.',

  '北京住房公积金贷款政策仍执行“认房认贷”政策':
    'Beijing’s housing provident fund loan policy continued to consider both home ownership and previous loan history.',

  '想申请公积金贷款时只能视为二套房':
    'An application for a housing provident fund loan could only be classified under second-home treatment.',

  '11月1日起，有商业贷款记录、无公积金贷款记录，且在北京市无房的公积金缴存职工家庭，可执行首套住房公积金贷款政策':
    'Starting November 1, households contributing to the housing provident fund that have a commercial loan history, no provident fund loan history, and no home in Beijing may qualify for first-home provident fund loan policies.'
}

export function evidenceText(
  original: string,
  zh: boolean
): string {
  if (zh) return original

  return englishTranslations[original] ?? original
}

export function hasEvidenceTranslation(
  original: string
): boolean {
  return Object.prototype.hasOwnProperty.call(
    englishTranslations,
    original
  )
}
